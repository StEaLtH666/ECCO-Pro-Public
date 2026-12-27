#!/usr/bin/env python3
"""WP7: the Production and Geek dashboards (offline, stdlib + PyYAML; nothing here runs Home Assistant or a browser).

The two dashboards (home-assistant/dashboards/ecco_production.yaml and ecco_geek.yaml) are GENERATED from the legacy ecco_pro.yaml and the new
cards by home-assistant/dashboards/build_product_dashboards.py. This suite proves:

  1. REPRODUCIBLE: both files equal a fresh build of the builder, byte for byte; LF only, ASCII, no tab, no trailing space on a new line.
  2. SHAPE: Production has exactly the seven views Overview, Gentle, Charge and export, Intelligence, Power flow, Settings and Scheduling and System
     Health (the Overview, the main page since 18 Dec 2026, carries the installed Overview's personalised 3D Energy Flow card, the ONLY 3D card of the file); Geek has Geek Mode, Inverter / Advanced, Safety, Manual Controls; view paths are unique; the legacy ecco_pro.yaml is untouched by this
     work (it still has its eleven views); every view starts with the status strip (STOP GRID CHARGING always visible) and the Gentle, Charge and export, Intelligence and Power flow views have exactly one scene shell with the dock cards of its mode (UI3, phase 2); the Overview has none (section [9b]).
  3. NO FUNCTION LOST: every card of the legacy dashboard is reused byte for byte (or with the builder's declared TEXT_EDITS), or is on the
     builder's DROPPED list and then has an identical (apart from comments, blank lines and the grid column width) twin that IS kept, or is one
     of the three Power Flow chart copies replaced by the one chart card, or is a heading renamed by exactly one text edit, or is RETIRED with a
     stated reason and a replacement that exists in the generated text. The counts add up.
  4. ONE CHART DEFINITION: exactly one `custom:ecco-power-flow-chart-card` mapping; no ApexCharts Power Flow chart is left in either new
     dashboard; the chart reads the long-term statistics of the dongle's own lifetime counters for the long periods.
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
 10. THE FOLDS (UI4, phone page height): only READ-ONLY legacy display tiles are folded, two groups in Production (the Intelligence tariff tiles; the System Health
     electrical detail and daily totals), none in Geek; each folded tile is semantically identical to its legacy card; no tile that carries a control, a health
     state or an alert is folded; the Fold card's own guard (run here under node) accepts every folded tile and refuses a control; the two Coming up variants are
     complementary at every width; the Fold card is registered in the manifest.
 12. UI5 (19 Dec 2026, section [12]): the four scene shell pages name their focus view and pins; hide_chips only on the main page's strip; the strip and the Gentle charging cards read the
     display twins while every kit, gate and recovery panel stays raw; the five start conditions of the Ready badges (and no start gate, which is not installed); tomorrow's price entities of the
     strategy cards; ONE tariff view (no Tariff now tile, the coverage line run under node); the Settings arrangement with exactly one stop holder; the System Health Clock row (run under node);
     and every generated card configuration accepted by its own card's validator (run under node).
 13. 26 Dec 2026 (ramp25, section [13]): the Morning report and the Tonight list on the Gentle page (and the precondition for the Morning view: the nightly package writes its pending text before it
     records the attempt), the five strategy cards, Solar trust and Road on no dashboard, and every strip's end-time sensors and End link.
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
# UI3 (owner direction 14 Dec, UI_SPEC 4.2): seven Production views; before: Overview, Intelligence, Settings and Scheduling, System Health.
# CHANGED DELIBERATELY (the owner's decision of 18 Dec 2026, "replace this": the real house on the main page): the eighth view, Real House (HA7, 16 Dec 2026), is gone. Its card moved into the first view, so Production has SEVEN views again.
check("Production views", [v["title"] for v in prod["views"]] == ["Overview", "Gentle", "Charge and export", "Intelligence", "Power flow", "Settings and Scheduling", "System Health"], str([v["title"] for v in prod["views"]]))
check("Production view paths are the ones the shell's navigation and the cards' links name (no ecco-real-house view any more)", [v["path"] for v in prod["views"]] == ["ecco-overview", "ecco-gentle", "ecco-charge-export", "ecco-intelligence", "ecco-power-flow", "ecco-settings", "ecco-system-health"])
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
    return [ln for ln in lines if ln.strip() and not ln.strip().startswith("#") and not re.match(r"^\s*columns: (\d+|full)$", ln)]
kept, dropped, replaced, renamed, retired, edited, folded, phone_folded = [], [], [], [], [], [], [], []
missing = []
for vi in range(len(src.views)):
    for si in range(len(src.sections(vi))):
        for ci in range(len(src.cards(vi, si))):
            key = (vi, si, ci)
            blk = "\n".join(src.card(vi, si, ci))
            if key in B.REPLACED_BY_CHART:
                replaced.append(key)
            elif key in B.RENAMED_HEADINGS:
                renamed.append(key)
                if "\n".join(src.heading_card(vi, si, ci)) not in all_new:
                    missing.append(key)
            elif key in B.TEXT_EDITS:
                edited.append(key)           # reused with exactly the declared edits (the edit table is applied to the legacy text here too)
                if "\n".join(B.edited(src, vi, si, ci)) not in all_new:
                    missing.append(key)
            elif key in B.HEALTH_EDITS:
                # UI5 (L7 C7): the System Health tile is reused with its declared Clock row (two counted single-line fragments); the same table is applied to the legacy text here
                edited.append(key)
                if "\n".join(B.health_card_lines(src, key)) not in all_new:
                    missing.append(key)
            elif key in B.FOLDED:
                # UI4: a read-only display tile folded behind the Fold card: the legacy text reused byte for byte, B.FOLD_SHIFT spaces deeper (it sits inside the fold's `cards:` list)
                # VD-03: with the declared FOLD_EDITS applied (B.fold_lines: the one tile that printed a health state loses that cell; every other folded tile is still byte for byte)
                folded.append(key)
                if "\n".join(B.fold_lines(src, key)) not in all_new:
                    missing.append(key)
            elif key in B.PHONE_FOLDED:
                # HA7: the legacy weather card sits inside the Phone Fold card: its text byte for byte, four spaces deeper, without the comment that leads the next legacy card (B.card_only)
                phone_folded.append(key)
                if "\n".join(B.shifted(B.card_only(src.card(*key)))) not in all_new:
                    missing.append(key)
            elif blk in all_new:
                kept.append(key)
            elif key == B.REAL_HOUSE_CARD and "\n".join(B.card_only(src.card(*key))) in all_new:
                # the Real House 3D card is KEPT on the main page (the first view), byte for byte, without the trailing blank lines and the comment of the NEXT legacy section that its YAML span runs over
                kept.append(key)
            elif key in B.RETIRED:
                retired.append(key)
            elif key in B.DROPPED:
                dropped.append(key)
            else:
                missing.append(key)
total = len(kept) + len(dropped) + len(replaced) + len(renamed) + len(retired) + len(edited) + len(folded) + len(phone_folded)
legacy_total = sum(len(src.cards(vi, si)) for vi in range(len(src.views)) for si in range(len(src.sections(vi))))
check("every legacy card is reused byte for byte (or folded, four spaces deeper), reused with its declared text edits, renamed by one edit, replaced by the chart, RETIRED with a reason, or on the DROPPED list", not missing, str(missing))
check("the counts add up to every legacy card", total == legacy_total, f"{total} vs {legacy_total}")
check("exactly the three ApexCharts Power Flow copies are replaced", sorted(replaced) == sorted(B.REPLACED_BY_CHART) and len(replaced) == 3)
bad = []
for key, (kept_at, reason) in B.DROPPED.items():
    twin = norm(src.card(*key))
    ok = any(norm(src.card(vi, si, ci)) == twin for (vi, si, ci) in kept + folded if (vi, si, ci) != key and norm(src.card(vi, si, ci)))   # UI4: a twin that is folded is still present
    if not ok and key not in B.REPLACED_BY_CHART:
        bad.append((key, kept_at))
check("every dropped card has an identical twin (apart from comments, blank lines and the grid column width) that IS kept (or folded: present all the same)", not bad, str(bad))
check("every dropped card has a stated reason of at least 10 characters", all(len(r[1]) >= 10 for r in B.DROPPED.values()))
check("the only renamed headings are the two named ones, each by one text edit", sorted(renamed) == sorted(B.RENAMED_HEADINGS) and len(renamed) == 2)
# UI3: the retired cards. Each has a reason and a marker that must appear in a generated file, so the replacement is proven to exist.
bad_ret = [k for k, (marker, reason) in B.RETIRED.items() if len(reason) < 25 or not marker or (marker not in all_new and marker not in "\n".join(B.HEADER_PRODUCTION.splitlines() + B.HEADER_GEEK.splitlines()))]
check("every RETIRED legacy card has a reason of at least 25 characters and its replacement (the marker) exists in the generated text or its header", not bad_ret, str(bad_ret))
check("no RETIRED card is also kept (the two tables cannot disagree)", not [k for k in B.RETIRED if k in kept], str([k for k in B.RETIRED if k in kept]))
check("the declared text edits are exactly the V1 wording of the Manual Controls view (COPY_AUDIT GK rows) plus the one K1 layout edit of its nine column slot grid, and each applies the stated number of times", sorted(B.TEXT_EDITS) == [(10, 0, 0), (10, 0, 1), (10, 0, 2), (10, 1, 1)] and all(len(B.edited(src, *k)) > 0 for k in B.TEXT_EDITS))
k1_grid = "\n".join(B.edited(src, 10, 1, 1))
check("K1 (F4): the nine column slot row grid of Manual Controls scrolls INSIDE its own card on a phone (card-mod overflow-x on ha-card, once); the same cards, entities and order as the legacy card, nothing removed",
      k1_grid.count("ha-card { overflow-x: auto; max-width: 100%; }") == 1 and k1_grid.replace("            card_mod:\n              style: |\n                ha-card { overflow-x: auto; max-width: 100%; }\n", "") == "\n".join(src.card(10, 1, 1))
      and "ha-card { overflow-x: auto; max-width: 100%; }" not in prod_text and geek_text.count("ha-card { overflow-x: auto; max-width: 100%; }") == 1)
def v1_lines(k):
    return [ln for ln in B.edited(src, *k) if not ln.strip().startswith("#") and ("Fallback V1" in ln or "(V1)" in ln or "known-good" in ln)]
check("after the edits the Manual Controls cards carry no V1 wording in any text they show (comment lines are not shown)", not [v1_lines(k) for k in B.TEXT_EDITS if v1_lines(k)], str([v1_lines(k) for k in B.TEXT_EDITS]))
check("the Energy Actions card is gone from Production and with it the reserve_panel edit (the Controls card owns the reserve panel)", "custom:ecco-energy-actions-card" not in prod_text and "reserve_panel" not in prod_text and not hasattr(B, "RESERVE_PANEL_EDIT"))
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
# UI3: the chart sits once, in the Power flow view (inside its scene shell as a dock); the three ApexCharts copies it replaced are gone
check("Production uses the chart card ONCE, in the Power flow view, as a dock of its scene shell", len(charts["production"]) == 1 and prod["views"][4]["sections"][1]["cards"][0]["docks"][0] is charts["production"][0], str(len(charts["production"])))
check("the definition is written once (one anchor, no alias needed)", prod_text.count("&ecco_power_flow_chart") == 1 and prod_text.count("*ecco_power_flow_chart") == 0)
check("no ApexCharts Power Flow chart is left in either new dashboard", apex_power == {"production": 0, "geek": 0}, str(apex_power))
c0 = charts["production"][0]
check("the chart reads the five power series and the six energy counters (total) and the six running daily counters", set(c0["entities"]) == {"solar", "house", "battery", "grid", "soc"} and set(c0["energy"]) == set(c0["today"]) == {"solar", "house", "import", "export", "charge", "discharge"})
RAW_LIFETIME = {"sensor.ecco_clock_dongle_ecco_total_pv_energy", "sensor.ecco_clock_dongle_ecco_total_load_energy", "sensor.ecco_clock_dongle_ecco_total_grid_import",
                "sensor.ecco_clock_dongle_ecco_total_grid_export", "sensor.ecco_clock_dongle_ecco_total_battery_charge", "sensor.ecco_clock_dongle_ecco_total_battery_discharge"}
check("every energy counter id is one of the dongle's six lifetime counters (the ids the Energy dashboard uses, statistics since the dongle was added; the alias _total ids start empty) and every running counter a _today alias", set(c0["energy"].values()) == RAW_LIFETIME and all(v.endswith("_today") for v in c0["today"].values()))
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
# 26 Dec 2026 (ramp25): the two helpers that hold the nightly start's last result and last attempted window, which the Morning report reads. They are not in the fixture's contract list; they are
# defined by the repository's own nightly package (read here, not assumed) and are let through ONE BY ONE: nothing else is allowed by this line.
NIGHTLY_PKG_TEXT = (REPO / "home-assistant" / "packages" / "ecco_gentle_nightly.yaml").read_text(encoding="utf-8")
NIGHTLY_HELPERS = {"input_text.ecco_nightly_last_result", "input_text.ecco_nightly_last_attempt"}
nightly_helpers_defined = all(re.search(r"(?m)^  " + i.split(".", 1)[1] + r":\s*$", NIGHTLY_PKG_TEXT) for i in NIGHTLY_HELPERS)
if nightly_helpers_defined:
    contract_ids |= NIGHTLY_HELPERS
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
geek_strips = []
walk(geek["views"], lambda m: geek_strips.append(m) if m.get("type") == "custom:ecco-status-strip-card" else None)
walk(geek["views"], lambda m: panels.append(m) if m.get("type") == "custom:ecco-recovery-panel-card" else None)
# UI3: the strip is the first block of EVERY view (UI_SPEC 1.3, 4.2, 4.3); before: one strip on the Production Overview only
check("one status strip per view (7 in Production, 4 in Geek, all the same mapping) and one Recovery panel (Geek)", len(strips) == 7 and len(geek_strips) == 4 and len(panels) == 1
      and all(x["entities"] == strips[0]["entities"] for x in strips + geek_strips))
check("every view starts with the status strip, in the first section, with STOP GRID CHARGING always visible (f4_always) and the strip's one control the same button",
      all(v["sections"][0]["cards"][0]["type"] == "custom:ecco-status-strip-card" and v["sections"][0]["cards"][0].get("f4_always") is True for v in prod["views"] + geek["views"]))
def f4_holders(view):
    held = []
    def f(m):
        for k, v in m.items():
            if isinstance(v, dict) and v.get("f4_button") == "button.ecco_clock_dongle_stop_grid_charging":
                held.append((m.get("type"), k))
    walk(view, f)
    return held
# the strip is the only CONTROL; the shell reads the same mapping (an alias of it) only to colour the scene when ECCO has stopped, and presses nothing
check("exactly one STOP GRID CHARGING control (the strip) per Production view: the f4 button id is configured on the strip, and otherwise only as the shell's read-only strip_entities alias",
      all(sorted(f4_holders(v)) in ([("custom:ecco-status-strip-card", "entities")], [("custom:ecco-scene-shell", "strip_entities"), ("custom:ecco-status-strip-card", "entities")]) for v in prod["views"]),
      str([f4_holders(v) for v in prod["views"]]))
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
                           "gentle_charge_recovery_arm", "ecco_recovery_arm", "custom:ecco-recovery-panel-card",
                           # UI3 (UI_SPEC S13): the reused Energy Actions card was the only Production holder of these; with it gone Production has no recovery control at all
                           "dump_to_grid_force_" + "restore_original", "dump_to_grid_accept_" + "current_state", "dump_to_grid_recovery_arm", "custom:ecco-energy-actions-card"]
check("Production carries none of the Gentle END buttons, the Force or Accept buttons of any feature, the URM recovery scripts or the recovery-arm switches, no Recovery panel and no Energy Actions card", not [t for t in FORBIDDEN_IN_PRODUCTION if t in prod_text], str([t for t in FORBIDDEN_IN_PRODUCTION if t in prod_text]))
# UI-11 before UI3: the Free Power and Dump to Grid END, the Dump Force-restore and Accept buttons were on Production only through the reused Energy Actions card (a stated exception).
# Now: the Charging card holds the Free Power START and END and the Exporting card the Dump END (a two-tap End and restore of a RUNNING session, kit allow-list); Force restore and Accept are NOT configured at all.
charging_cards, exporting_cards = [], []
walk(prod["views"], lambda m: charging_cards.append(m) if m.get("type") == "custom:ecco-charging-card" else None)
walk(prod["views"], lambda m: exporting_cards.append(m) if m.get("type") == "custom:ecco-exporting-card" else None)
check("UI-11 (UI3): the Free Power END is on the Charging master card and the Dump to Grid END on the Exporting card; Dump to Grid has a guarded start script; no Force restore, Accept or recovery arm is configured",
      len([c for c in charging_cards if "free_power" in c]) == 1 and [c for c in charging_cards if "free_power" in c][0]["free_power"]["end_restore"].endswith("end_free_power_restore_now")
      and len(exporting_cards) == 1 and exporting_cards[0]["dump_to_grid"]["end_restore"].endswith("end_dump_to_grid_restore_now")
      and exporting_cards[0]["dump_to_grid"]["guarded_start"] == "script.ecco_dump_to_grid_start_guarded"
      and not any(k.startswith("recovery_") for k in exporting_cards[0]["dump_to_grid"]), str(len(exporting_cards)))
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
check("the Production status strip is the first section of every view", all(v["sections"][0]["cards"][0]["type"] == "custom:ecco-status-strip-card" for v in prod["views"]))
check("the status strip is not wrapped by the mode shell (the shell refuses a control in its always-visible list)", "custom:ecco-mode-shell" not in prod_text and "custom:ecco-mode-shell" not in geek_text)
# UI3 (owner direction of 14 Dec 2026, item 4): STOP GRID CHARGING is consistently accessible in Production, so every strip is configured f4_always. Before: "not configured always-on in Production" (UI-12).
check("the F4 region is configured always-on in Production (owner direction 14 Dec, item 4): every strip carries f4_always: true (seven views: STOP GRID CHARGING is on every page, the main page included)", all(x.get("f4_always") is True for x in strips) and prod_text.count("f4_always: true") == 7)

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
    "sensor.ecco_energy_pv_total": "the alias lifetime counter; the chart reads the dongle's own counter instead (statistics since the dongle was added, not from the alias's first compile)",
    "sensor.ecco_energy_load_total": "same: the chart reads the dongle's own load counter",
    "sensor.ecco_energy_grid_import_total": "same: the chart reads the dongle's own grid import counter",
    "sensor.ecco_energy_grid_export_total": "same: the chart reads the dongle's own grid export counter",
    "sensor.ecco_energy_battery_charge_total": "same: the chart reads the dongle's own battery charge counter",
    "sensor.ecco_energy_battery_discharge_total": "same: the chart reads the dongle's own battery discharge counter",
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
# UI4: the folded legacy tiles are the legacy text B.FOLD_SHIFT spaces deeper: they are reused text, not new text (exactly those blocks, nothing else is excused)
# VD-03: the legacy text is the UNEDITED text: the lines a declared fold edit changes are NEW text and are held to the new-text checks below
FOLD_LEGACY = {ln for key in B.FOLDED for ln in B.shifted(src.card(*key))} | {ln for key in B.PHONE_FOLDED for ln in B.shifted(src.card(*key))}
_ref_sets = {}
def new_lines(t, ref):
    if id(ref) not in _ref_sets:
        _ref_sets[id(ref)] = set(ref.split("\n")) | FOLD_LEGACY
    known = _ref_sets[id(ref)]
    return [ln for ln in t.split("\n") if ln not in known]
for nm, t in (("production", prod_text), ("geek", geek_text)):
    nl = "\n".join(new_lines(t, legacy_text))
    check(f"{nm}: no IP address, URL or token in the new text", not re.search(r"(?<![0-9.])(?:\d{1,3}\.){3}\d{1,3}(?![0-9.])|[A-Za-z][A-Za-z0-9+.-]*://|\bghp_|eyJ[A-Za-z0-9_-]{8,}\.", nl))
    check(f"{nm}: no Intelligence entity id (the advisory-contract scan forbids it outside the Intelligence files)", "ecco_" "intel_" not in t)
    check(f"{nm}: new text has no trailing space", not any(ln != ln.rstrip() for ln in new_lines(t, legacy_text)))
KNOWN = {"custom:button-card", "custom:apexcharts-card", "custom:sunsynk-power-flow-card", "custom:flex-horseshoe-card", "custom:ecco-weather-solar-card", "custom:ecco-flow-3d-card",
         "custom:ecco-energy-actions-card", "custom:ecco-tou-settings-card", "custom:ecco-advanced-config-card", "custom:ecco-fallback-recovery-card", "custom:ecco-energy-flow-card",
         "custom:ecco-status-strip-card", "custom:ecco-power-flow-chart-card", "custom:ecco-recovery-panel-card",
         "custom:ecco-scene-shell", "custom:ecco-charging-card", "custom:ecco-exporting-card", "custom:ecco-controls-card", "custom:ecco-strategy-card", "custom:ecco-fold-card",
         "custom:ecco-phone-fold-card"}
used = set()
for d in (prod, geek):
    walk(d["views"], lambda m: used.add(m["type"]) if isinstance(m.get("type"), str) and m["type"].startswith("custom:") else None)
check("every custom card type is known", used <= KNOWN, str(used - KNOWN))
for t in ("ecco-status-strip-card", "ecco-power-flow-chart-card", "ecco-recovery-panel-card"):
    check(f"{t}: the card file exists in frontend/", (REPO / "frontend" / t / f"{t}.js").is_file())
for t in ("ecco-scene-shell", "ecco-charging-card", "ecco-exporting-card", "ecco-controls-card", "ecco-strategy-card"):
    check(f"{t}: the built card bundle exists in frontend/", (REPO / "frontend" / t / "dist" / f"{t}.js").is_file())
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
# UI3: Force restore and Accept of Dump to Grid left Production with the Energy Actions card (UI_SPEC S13). start_dump_to_grid_now is CONFIGURED (the Exporting card needs the id) but never pressed by it: Dump to Grid starts only through its guarded script.
PROD_RAW = {"stop_grid_charging", "start_free_power_charge_now", "end_free_power_restore_now", "start_dump_to_grid_now", "end_dump_to_grid_restore_now"}
GEEK_RAW = ({"stop_grid_charging", "end_gentle_lease_restore_when_safe", "end_and_keep_grid_stopped", "gentle_charge_force_" + "restore_original", "gentle_charge_accept_" + "current_state",
             "ecco_fall" + "back_profile_review_current_configuration", "load_all_current_tou_slots_to_manual_staging", "load_current_reg244_to_staging", "apply_staged_reg244_settings",
             "restore_original_" + "reg244", "sync_inverter_clock"}
            | {f"load_current_slot_{n}_to_manual_staging" for n in SLOTS} | {f"apply_manual_slot_{n}_settings" for n in SLOTS})
check("WS-08 (dashboards): the raw dongle buttons the Production dashboard names are exactly this list (F4, the Free Power start and end, the Dump to Grid end, and the configured but never pressed Dump start); a new one needs a deliberate edit",
      set(DEVB.findall(prod_text)) == PROD_RAW, str(set(DEVB.findall(prod_text)) ^ PROD_RAW))
check("WS-08 (dashboards): the raw dongle buttons the Geek dashboard presses are exactly this list (F4 and the Recovery panel's END and Gentle buttons, the profile Review, the TOU staging and apply rows, the register 244 rows, the clock sync); a new one needs a deliberate edit",
      set(DEVB.findall(geek_text)) == GEEK_RAW, str(set(DEVB.findall(geek_text)) ^ GEEK_RAW))

# ------------------------------------------------------------------------------------------------------------------------------
print("[9] the seven views and their cards (UI3): every new card is configured with keys it knows, in the shape its own validator wants")
def ts_list(rel: str, const: str) -> list[str]:
    t = (REPO / "frontend" / rel).read_text(encoding="utf-8")
    m = re.search(r"(?:export )?const " + const + r"(?:: [^=]+)? = \[(.*?)\]", t, re.S)
    return re.findall(r'"([a-z0-9_-]+)"', m.group(1)) if m else []
SHELL_CFG = "ecco-scene-shell/src/config.ts"
node_keys, today_keys, prot_keys, nav_keys = (ts_list(SHELL_CFG, c) for c in ("NODE_KEYS", "TODAY_KEYS", "PROTECTION_KEYS", "NAV_KEYS"))
check("the card sources expose their key lists", len(node_keys) == 8 and len(today_keys) == 9 and len(prot_keys) == 2 and len(nav_keys) == 4, f"{len(node_keys)} {len(today_keys)} {len(prot_keys)} {len(nav_keys)}")
shells = []
walk(prod["views"], lambda m: shells.append(m) if m.get("type") == "custom:ecco-scene-shell" else None)
def shell_of(view):
    """The scene shell card of a view (by type, not by position: the Gentle page opens with the Morning report and the Tonight list, section [13])."""
    return next((c for s in view["sections"] for c in s["cards"] if c.get("type") == "custom:ecco-scene-shell"), None)
check("four Production views carry one scene shell each: the second block (after the strip) on the Charge and export, Intelligence and Power flow pages, the fourth on the Gentle page (after the strip, the Morning report and the Tonight list); the Overview has none since 18 Dec 2026",
      len(shells) == 4 and [[i for i, s in enumerate(v["sections"]) if s["cards"][0].get("type") == "custom:ecco-scene-shell"] for v in prod["views"]] == [[], [3], [1], [1], [1], [], []])
modes = [shell_of(v).get("mode") for v in prod["views"] if shell_of(v) is not None]
check("the four shell modes are used in their views: gentle, masters, strategy, history (Overview, Settings and System Health have no scene shell)", modes == ["gentle", "masters", "strategy", "history"], str(modes))
check("every shell node, today, protections and nav key is one the shell knows, and its strip_entities is the strip's mapping",
      all(set(c["nodes"]) <= set(node_keys) and set(c.get("today", {})) <= set(today_keys) and set(c["protections"]) <= set(prot_keys) and set(c.get("nav", {})) - {"paths"} <= set(nav_keys)
          and c["strip_entities"] == strips[0]["entities"] for c in shells))
check("every shell has the five live nodes the pins need and the mains flag that decides GRID OUTAGE", all({"solar", "house", "battery_power", "battery_soc", "grid_power", "grid_outage"} <= set(c["nodes"]) for c in shells))
check("the mains flag of the shell and of the strip is the one entity (exactly off is an outage, anything else is unknown)", all(c["nodes"]["grid_outage"] == strips[0]["entities"]["grid_connected"] for c in shells))
check("the shell's battery node is the dongle's own sensor (discharge positive), the sign the pins' words expect, never the chart-flipped one", all(c["nodes"]["battery_power"].endswith("_ecco_battery_output_power") for c in shells))
docks = [d for c in shells for d in c["docks"]]
check("the docks are exactly: Gentle, the two masters, Today and Tomorrow strategy, the chart (the Tonight and Tomorrow cards of the Overview are standalone cards of the main page's column, section [9b])", [d["type"].split(":")[1] + ":" + str(d.get("view", "")) for d in docks] ==
      ["ecco-charging-card:gentle", "ecco-charging-card:master", "ecco-exporting-card:", "ecco-strategy-card:today", "ecco-strategy-card:tomorrow", "ecco-power-flow-chart-card:"], str([d["type"] for d in docks]))
charging_views = ts_list("ecco-charging-card/src/config.ts", "VIEWS")
strategy_views = ts_list("ecco-strategy-card/src/config.ts", "VIEWS")
check("every charging and strategy card names a view its card knows; the charging cards name the device and the plan helpers", charging_views == ["tonight", "gentle", "master", "settings", "full"] and strategy_views == ["both", "today", "tomorrow", "tomorrow-dock", "tonight", "solar", "morning", "road"]
      and all(c["view"] in charging_views and c["device"] == "ecco_clock_dongle" and set(c["plan"]) <= {"entity_prefix", "reserve", "battery_soc", "control_lock"} for c in charging_cards)
      and all(c["view"] in strategy_views for c in [d for d in docks if d["type"] == "custom:ecco-strategy-card"]))
strategy_cards_all = []
walk(prod["views"], lambda m: strategy_cards_all.append(m) if m.get("type") == "custom:ecco-strategy-card" else None)
dump_required = ts_list("ecco-exporting-card/src/config.ts", "REQUIRED")   # a non-exported const of the card's config.ts
check("the Exporting card has every key its validator requires", dump_required and set(dump_required) <= set(exporting_cards[0]["dump_to_grid"]), str(set(dump_required) - set(exporting_cards[0]["dump_to_grid"])))
controls = []
walk(prod["views"], lambda m: controls.append(m) if m.get("type") == "custom:ecco-controls-card" else None)
check("one Controls card on the Overview, with the reserve helper the guarded reserve script writes", len(controls) == 1 and controls[0]["plan"]["reserve"] == "input_number.ecco_minimum_reserve_soc" and prod["views"][0]["sections"][3]["cards"][0] is controls[0])
check("the two cards that link to another view use the dashboard's registered path (ecco-production)", all(d.get("link", "/ecco-production/x").startswith("/ecco-production/") for d in strategy_cards_all) and all(c.get(k, "/ecco-production/x").startswith("/ecco-production/") for c in charging_cards for k in ("gentle_path", "settings_path")))
check("no card of the new set carries the Intelligence ids, a plate, an address or a token (the shell's scene block names only the sun and the weather)", all(set(c["scene"]) <= {"sun", "weather"} for c in shells))
check("the Production Settings view carries the Charging settings card (flat) and the guarded TOU card; the Intelligence view carries both strategy docks and the compact weather card",
      # CHANGED DELIBERATELY (UI5, L8 C3; K1 fix round): the Settings view is the strip, then the heading, the time-slot editor with its defaults note (two columns, two grid rows) and the Gentle settings as two one column cards; see section [12]
      [[c["type"] for c in s["cards"]] for s in prod["views"][5]["sections"][1:]] == [["heading"], ["custom:ecco-tou-settings-card", "markdown"], ["custom:ecco-charging-card"], ["custom:ecco-charging-card"]]
      and [c["type"] for c in prod["views"][3]["sections"][2]["cards"]] == ["custom:ecco-phone-fold-card"]
      and [c["type"] for c in prod["views"][3]["sections"][2]["cards"][0]["cards"]] == ["custom:ecco-weather-solar-card", "entities"])
# ------------------------------------------------------------------------------------------------------------------------------
print("[9b] the main page (the owner's decision of 18 Dec 2026): the real house, large on the left; the Charging, Strategy and Controls cards in a column on the right")
HOUSE = "custom:ecco-flow-3d-card"
def pointers_of(doc, ctype):
    """RFC 6901 pointers of every mapping of type `ctype` in a parsed dashboard."""
    found = []
    def go(o, path):
        if isinstance(o, dict):
            if o.get("type") == ctype:
                found.append("/" + "/".join(str(x) for x in path))
            for k, v in o.items():
                go(v, path + [k])
        elif isinstance(o, list):
            for i, v in enumerate(o):
                go(v, path + [i])
    go(doc, [])
    return found
main = prod["views"][0]
secs = main["sections"]
check("Production holds EXACTLY ONE 3D card (the owner's preservation tooling and test_flow_3d_card.py require it), and it is in the first view at the pointer the builder names",
      prod_text.count("type: " + HOUSE) == 1 and pointers_of(prod, HOUSE) == [B.REAL_HOUSE_POINTER] == ["/views/0/sections/1/cards/0"], str(pointers_of(prod, HOUSE)))
check("no Production view is called Real House, no view has the path ecco-real-house, and the generator has no switch or constant for such a view any more",
      not [v for v in prod["views"] if v["title"] == "Real House" or v["path"] == "ecco-real-house"] and "ecco-real-house" not in prod_text and not hasattr(B, "REAL_HOUSE_VIEW") and not hasattr(B, "INCLUDE_REAL_HOUSE_VIEW")
      and len(prod["views"]) == 7)
check("the legacy Real House card is KEPT (not retired), and the card of the main page is the installed Overview's card, parsed equal (the byte-for-byte block comparison is in test_ecco_product_dashboards_gate.py [5])",
      B.REAL_HOUSE_CARD == (0, 2, 0) and (0, 2, 0) not in B.RETIRED and (0, 2, 0) in kept and secs[1]["cards"][0] == legacy["views"][0]["sections"][2]["cards"][0])
check("the main page has exactly four sections: the strip, the house alone, and the column of three cards in TWO one-column sections (K1: Tonight and Tomorrow, then the Controls)",
      [[c["type"] for c in s["cards"]] for s in secs] == [["custom:ecco-status-strip-card"], [HOUSE], ["custom:ecco-charging-card", "custom:ecco-strategy-card"], ["custom:ecco-controls-card"]],
      str([[c["type"] for c in s["cards"]] for s in secs]))
check("PHONE (one column): the page flows strip, the house, then the right-hand cards in the order Tonight (Charging), Tomorrow (Strategy), Controls: the cards in document order",
      [c["type"] for s in secs for c in s["cards"]] == ["custom:ecco-status-strip-card", HOUSE, "custom:ecco-charging-card", "custom:ecco-strategy-card", "custom:ecco-controls-card"])
check("DESKTOP and TABLET: a sections view of three columns at most; the strip spans all three, the house two (about two thirds), the column one (about one third)",
      main.get("type") == "sections" and main.get("max_columns") == B.MAIN_PAGE_COLUMNS == 3 and [s["column_span"] for s in secs] == [3, 2, 1, 1]
      and (B.MAIN_HOUSE_SPAN, B.MAIN_COLUMN_SPAN) == (2, 1) and secs[0]["column_span"] == B.MAIN_PAGE_COLUMNS and secs[1]["column_span"] + secs[2]["column_span"] == B.MAIN_PAGE_COLUMNS == secs[1]["column_span"] + secs[3]["column_span"]
      and secs[1].get("row_span") == B.MAIN_HOUSE_ROW_SPAN == 2 and all("row_span" not in s for s in (secs[0], secs[2], secs[3]))
      and [v.get("max_columns") for v in prod["views"][1:]] == [4, 4, 4, 4, B.SETTINGS_PAGE_COLUMNS, 4] and B.SETTINGS_PAGE_COLUMNS == 3)   # UI5: the Settings view is three columns at most (section [12])
check("the status strip is the first card of the first section of the main page, full width and always visible (f4_always), and it is a top-level card: not inside a fold, a phone fold or a shell",
      secs[0]["cards"][0]["type"] == "custom:ecco-status-strip-card" and secs[0]["cards"][0].get("f4_always") is True and len(secs[0]["cards"]) == 1 and secs[0]["cards"][0]["grid_options"] == {"columns": "full", "rows": "auto"})
inside = []
walk(main, lambda m: inside.append(m["type"]) if m.get("type") in ("custom:ecco-fold-card", "custom:ecco-phone-fold-card", "custom:ecco-scene-shell", "custom:ecco-mode-shell") else None)
check("the main page has no fold, no phone fold and NO scene shell (the generic illustration is gone from it); the shells of the other four views stay", inside == [] and "custom:ecco-scene-shell" not in json.dumps(main)
      and [v["path"] for v in prod["views"] if "custom:ecco-scene-shell" in json.dumps(v)] == ["ecco-gentle", "ecco-charge-export", "ecco-intelligence", "ecco-power-flow"])
CHARGING_SURFACES = ts_list("ecco-charging-card/src/config.ts", "SURFACES")   # scene, dock, flat
check("the three right-hand cards are standalone cards of the column (not docks of a shell), each with the surface its own validator accepts for a page: flat",
      all(c.get("surface") == "flat" for c in secs[2]["cards"]) and not any("docks" in c for c in secs[2]["cards"]) and CHARGING_SURFACES == ["scene", "dock", "flat"]
      and 'surface !== "flat"' in (REPO / "frontend" / "ecco-strategy-card" / "src" / "config.ts").read_text(encoding="utf-8") and 'surface !== "flat"' in (REPO / "frontend" / "ecco-controls-card" / "src" / "config.ts").read_text(encoding="utf-8"))
check("the column's cards are the Tonight view of the Charging card, the Tomorrow dock view of the Strategy card (linking to the Intelligence view) and the Controls card, sharing the plan and strategy anchors that the later views alias",
      secs[2]["cards"][0]["view"] == "tonight" and secs[2]["cards"][1]["view"] == "tomorrow-dock" and secs[2]["cards"][1]["link"] == "/ecco-production/ecco-intelligence"
      and "plan: &plan" in prod_text and prod_text.index("plan: &plan") < prod_text.index("plan: *plan") and prod_text.index("entities: &strategy_entities") < prod_text.index("entities: *strategy_entities")
      and prod_text.index("scene: &scene") > prod_text.index("title: Gentle") and prod_text.index("nodes: &nodes") > prod_text.index("title: Gentle"))
check("the shared shell blocks (scene, nodes, protections) are now written by the Gentle view's shell and aliased by the other three, and every shell still reads the strip's mapping",
      all(shell_of(prod["views"][i])["nodes"] == shell_of(prod["views"][1])["nodes"] for i in (1, 2, 3, 4)) and prod_text.count("&nodes") == 1 and prod_text.count("*nodes") == 3)
check("the main page's text carries no STOP GRID CHARGING control other than the strip's (the 3D card and the three cards hold no f4 button), and no recovery, END or Force control",
      [(m.get("type"), k) for m in [c for s in secs for c in s["cards"]] for k, v in m.items() if isinstance(v, dict) and v.get("f4_button")] == [("custom:ecco-status-strip-card", "entities")])

# the Production wording of the NEW text (the legacy cards keep theirs): titles, headings and markdown bodies written by the builder
FORBIDDEN_WORDS = re.compile(r"\b(?:known-good|fallback|failback|SHADOW|V1|register|lease|dead-man|watchdog)\b", re.I)
legacy_lines = set(legacy_text.split("\n"))
new_prose = [ln for ln in prod_text.split("\n") if ln not in legacy_lines and re.match(r"\s*(?:- )?(?:title|heading|name|content):", ln) or (ln not in legacy_lines and ln.startswith("# ") is False and re.match(r"^\s{14,}[A-Z][a-z]+ .*[a-z]\.$", ln))]
check("the text the builder writes into Production carries none of the words Production forbids", not [ln for ln in new_prose if FORBIDDEN_WORDS.search(ln)], str([ln for ln in new_prose if FORBIDDEN_WORDS.search(ln)][:3]))

# ------------------------------------------------------------------------------------------------------------------------------
print("[10] the folds (UI4): only read-only legacy display tiles, one group per page, and the Fold card's own guard agrees")
import shutil
import subprocess
folds = []
walk(prod["views"], lambda m: folds.append(m) if m.get("type") == "custom:ecco-fold-card" else None)
in_view = {v["path"]: [c for sec in v["sections"] for c in sec["cards"] if c.get("type") == "custom:ecco-fold-card"] for v in prod["views"]}
check("Production has exactly two folds, one in Intelligence and one in System Health; no other Production view and no Geek view has one",
      len(folds) == 2 and [len(in_view[p]) for p in ("ecco-intelligence", "ecco-system-health")] == [1, 1] and sum(len(x) for x in in_view.values()) == 2 and "custom:ecco-fold-card" not in geek_text,
      str({k: len(v) for k, v in in_view.items()}))
check("each fold names only options the card knows, is full width, and carries a plain ASCII title (at most 80 characters) and a contents line (at most 200)",
      all(set(f) <= {"type", "title", "contents", "grid_options", "cards"} and f["grid_options"] == {"columns": "full", "rows": "auto"} and f["title"].isascii() and 0 < len(f["title"]) <= 80
          and f["contents"].isascii() and 0 < len(f["contents"]) <= 200 and len(f["cards"]) >= 1 for f in folds))
legacy_card = lambda vi, si, ci: legacy["views"][vi]["sections"][si]["cards"][ci]
def with_fold_edits(obj, key):
    """The legacy card as the fold shows it (VD-03): every declared fold edit applied to every string of the parsed card (the same replacements B.fold_lines makes on the text)."""
    edits = B.FOLD_EDITS.get(key, [])
    if isinstance(obj, str):
        for o, n, _times in edits:
            obj = obj.replace(o, n)
        return obj
    if isinstance(obj, list):
        return [with_fold_edits(x, key) for x in obj]
    if isinstance(obj, dict):
        return {k: with_fold_edits(v, key) for k, v in obj.items()}
    return obj
def with_health_edits(obj, key):
    """The legacy System Health tile as the Production page draws it (UI5, L7 C7): every declared health edit applied to every string of the parsed card (the same replacements B.health_card_lines makes on the text)."""
    edits = B.HEALTH_EDITS.get(key, [])
    if isinstance(obj, str):
        for o, n, _times in edits:
            obj = obj.replace(o, n)
        return obj
    if isinstance(obj, list):
        return [with_health_edits(x, key) for x in obj]
    if isinstance(obj, dict):
        return {k: with_health_edits(v, key) for k, v in obj.items()}
    return obj
for fid, (ftitle, fcontents, fkeys) in B.FOLDS.items():
    got = [f for f in folds if f["title"] == ftitle]
    check(f"fold '{fid}': its cards are, in order, semantically identical to the legacy cards {fkeys} (not re-typed), apart from the declared fold edits (VD-03)",
          len(got) == 1 and got[0]["cards"] == [with_fold_edits(legacy_card(*k), k) for k in fkeys] and got[0]["contents"] == fcontents, str(len(got)))
check("VD-03: the declared fold edits are exactly two (VD-03 on the folded Electrical detail tile; UI5 on the folded Octopus Tariff Intelligence tile, which gains the tomorrow's-rates coverage line), each applies the stated number of times to the legacy text, and no legacy card that is not folded has one",
      sorted(B.FOLD_EDITS) == [(B.V_OVERVIEW, 7, 0), (B.V_INTEL, 0, 8)] and all(k in B.FOLDED for k in B.FOLD_EDITS)
      and all("\n".join(src.card(*k)).count(o) == n for k, es in B.FOLD_EDITS.items() for o, _nw, n in es)
      and not (set(B.FOLD_EDITS) & set(B.TEXT_EDITS)), str(sorted(B.FOLD_EDITS)))
check("VD-03: every folded tile except the two edited ones is still byte for byte the legacy text (four spaces deeper)", all(B.fold_lines(src, k) == B.shifted(src.card(*k)) for k in B.FOLDED if k not in B.FOLD_EDITS))
check("the builder's FOLDED table is exactly the cards inside the two folds (nothing else is folded, no legacy card is in two places)",
      sorted(B.FOLDED) == sorted(k for _t, _c, keys in B.FOLDS.values() for k in keys) and len(B.FOLDED) == sum(len(keys) for _t, _c, keys in B.FOLDS.values()) == sum(len(f["cards"]) for f in folds))
# what stays OUT of the folds: the legacy tiles that carry a health state, an alert or a data-honesty statement stay top-level, exactly as before
def top_level_cards(view_path):
    v = next(x for x in prod["views"] if x["path"] == view_path)
    return [c for sec in v["sections"] for c in sec["cards"]]
sh_top = top_level_cards("ecco-system-health")
# CHANGED DELIBERATELY (VD-03, review of 15 Dec 2026): the page gains ONE open tile, "Inverter" (its state, warning and fault), between the System Health tile and the fold: the inverter's alarm or
# fault was shown only inside the closed fold. The heading, the System Health tile (byte for byte the legacy card) and the fold keep their places; the list of top-level types gains one button-card.
check("System Health: the heading with its three health badges, the System Health tile (the red and green rows ARE the page) and the open Inverter tile stay open, before the fold; the tile is the legacy card with the one declared Clock row (UI5, section [12])",
      [c.get("type") for c in sh_top] == ["custom:ecco-status-strip-card", "heading", "custom:button-card", "custom:button-card", "custom:ecco-fold-card"] and len(sh_top[1].get("badges") or []) == 3
      and sh_top[2].get("name") == "System Health" and sh_top[2] == with_health_edits(legacy_card(B.V_SYSTEM, 0, 4), (B.V_SYSTEM, 0, 4)) and sh_top[3].get("name") == "Inverter")
in_top = top_level_cards("ecco-intelligence")
check("Intelligence: the Tariffs heading stays open and directly above the fold; the strategy docks are not folded; the weather card and the dampening card sit in the Phone Fold card (HA7), not in the read-only Fold card",
      [c.get("type") for c in in_top] == ["custom:ecco-status-strip-card", "custom:ecco-scene-shell", "custom:ecco-phone-fold-card", "heading", "custom:ecco-fold-card"])
pf_top = top_level_cards("ecco-power-flow")
check("Power flow: the chart's data-status line (a data-honesty statement) stays open, exactly as before",
      [c.get("type") for c in pf_top] == ["custom:ecco-status-strip-card", "custom:ecco-scene-shell", "custom:button-card"] and pf_top[2] == legacy_card(B.V_OVERVIEW, 6, 0))
never_folded = ("custom:ecco-phone-fold-card", "custom:ecco-status-strip-card", "custom:ecco-scene-shell", "custom:ecco-charging-card", "custom:ecco-exporting-card", "custom:ecco-controls-card", "custom:ecco-strategy-card",
                "custom:ecco-tou-settings-card", "custom:ecco-recovery-panel-card", "custom:ecco-fallback-recovery-card", "custom:ecco-power-flow-chart-card", "custom:ecco-weather-solar-card")
inner = [c for f in folds for c in f["cards"]]
check("no ECCO card of any kind (STOP GRID CHARGING, the guarded TOU editor, the Exporting start panel, the Gentle WHY panel, the recovery panel) is inside a fold",
      not [c["type"] for c in inner if c["type"] in never_folded or c["type"].startswith("custom:ecco-")], str([c["type"] for c in inner]))
# an independent, Python-side proof that every folded tile is a plain display: type, explicit none or more-info actions everywhere, no template, no service key, no screen-less visibility kind, no script that acts
ACT_OK = {"none", "more-info"}
def py_blockers(c):
    why = []
    if c.get("type") not in ("heading", "markdown", "custom:apexcharts-card", "custom:button-card"):
        why.append("type")
    if c.get("type") == "custom:button-card" and (c.get("tap_action") or {}).get("action") not in ACT_OK:
        why.append("tap_action")
    def w(o, path=""):
        if isinstance(o, dict):
            for k, v in o.items():
                if k in ("perform_action", "service", "service_data", "call-service", "navigation_path", "url_path", "confirmation", "template"):
                    why.append(path + k)
                if k == "action" and v not in ACT_OK:
                    why.append(path + k)
                if k.endswith("_action") and not isinstance(v, dict):
                    why.append(path + k)
                w(v, path + k + ".")
        elif isinstance(o, list):
            for i, v in enumerate(o):
                w(v, path)
        elif isinstance(o, str) and re.search(r"callService|call-service|perform-action|perform_action|hass\s*\.\s*call|callApi|fetch\s*\(|XMLHttpRequest|navigate\s*\(|window\s*\.\s*open|location\s*\.|localStorage|sessionStorage|toggle", o, re.I):
            why.append(path + "script")
    w(c)
    for cond in c.get("visibility") or []:
        if not (isinstance(cond, dict) and cond.get("condition") == "screen"):
            why.append("visibility kind")
    return why
check("every folded tile passes the independent Python check: a display type, tap and hold actions only none or more-info, no template, no service, navigation or confirmation key, no script that acts, only screen visibility",
      not [(c.get("name") or c["type"], py_blockers(c)) for c in inner if py_blockers(c)], str([(c.get("name") or c["type"], py_blockers(c)) for c in inner if py_blockers(c)][:3]))
check("the check can fail: a copy of a folded tile that toggles, calls a service or names a template is found by it",
      all(py_blockers(m) for m in ({**inner[1], "tap_action": {"action": "toggle"}}, {**inner[1], "tap_action": {"action": "call-service", "service": "button.press"}}, {**inner[1], "template": "ecco_stat"},
                                   {k: v for k, v in inner[1].items() if k != "tap_action"}, {"type": "custom:ecco-controls-card"})))
# the Fold card's own guard, run under node over the very same cards (the card refuses by itself what it must not fold)
NODE = shutil.which("node")
check("node is available (required, never skipped)", NODE is not None, "install Node 20 or newer")
if NODE:
    FOLD_JS = (REPO / "frontend" / "ecco-fold-card" / "ecco-fold-card.js").as_uri()
    RUNNER = "const {partition, validateConfig} = await import(process.argv[1]); let s=''; for await (const c of process.stdin) s+=c; const j=JSON.parse(s); " \
             "console.log(JSON.stringify({parts: j.folds.map(f=>{const p=partition(f.cards); return {folded:p.folded.length, kept:p.kept.map(k=>k.reasons)}}), valid: j.folds.map(f=>validateConfig(f).ok), " \
             "neg: j.neg.map(c=>partition([c]).kept.length)}))"
    neg = [{**inner[1], "tap_action": {"action": "toggle"}}, {**inner[1], "tap_action": {"action": "call-service", "service": "button.press"}}, {"type": "custom:ecco-controls-card"},
           {k: v for k, v in inner[1].items() if k != "tap_action"}, {"type": "entities", "entities": ["switch.example"]}]
    p = subprocess.run([NODE, "--input-type=module", "-e", RUNNER, FOLD_JS], input=json.dumps({"folds": folds, "neg": neg}).encode("utf-8"), capture_output=True, timeout=60)
    check("the Fold card's guard runs under node over the generated folds without an error", p.returncode == 0, p.stderr.decode("utf-8", "replace")[:300])
    r = json.loads(p.stdout.decode("utf-8")) if p.returncode == 0 else {"parts": [], "valid": [], "neg": []}
    check("the Fold card's own guard folds EVERY tile of both generated folds and keeps none open (its validator accepts both configurations)",
          [x["folded"] for x in r["parts"]] == [len(f["cards"]) for f in folds] and all(x["kept"] == [] for x in r["parts"]) and r["valid"] == [True, True], str(r))
    check("the guard is not vacuous: a toggle, a service call, an ECCO card, a button-card with no tap_action and an entities card are all kept open (refused for folding)", r["neg"] == [1, 1, 1, 1, 1], str(r["neg"]))
# the two Coming up variants: Home Assistant's wrapper does not apply a hosted tile's visibility, so the Fold card does; exactly one variant must be visible at every width
def mq(q, w):
    m = re.fullmatch(r"\((min|max)-width:\s*(\d+)px\)", q.strip())
    return w >= int(m.group(2)) if m.group(1) == "min" else w <= int(m.group(2))
variants = [c for c in inner if c.get("visibility")]
check("exactly two tiles carry a visibility rule (the two Coming up variants) and for every width from 320 to 2560 px exactly one of them is visible",
      len(variants) == 2 and all(v["visibility"] and v["visibility"][0]["condition"] == "screen" for v in variants)
      and all(sum(all(mq(c["media_query"], w) for c in v["visibility"]) for v in variants) == 1 for w in (320, 390, 768, 1280, 1599, 1600, 1695, 1696, 1920, 2560)))
for fid, f in zip(("intelligence", "system health"), folds):
    n_phone = sum(1 for c in f["cards"] if all(mq(x["media_query"], 390) for x in (c.get("visibility") or [])))
    check(f"the {fid} fold has {len(f['cards'])} cards, of which {n_phone} are visible on a phone (the count the heading shows)", n_phone == (3 if fid == "intelligence" else 2), str(n_phone))
man = yaml.safe_load((REPO / "deployment" / "ha-manifest.yaml").read_text(encoding="utf-8"))
asset = [a for a in man["frontend_assets"] if a["source"] == "frontend/ecco-fold-card/ecco-fold-card.js"]
check("the Fold card is registered in the deployment manifest (without its resource the folded tiles would not be drawn) and its file exists",
      len(asset) == 1 and asset[0]["resource_url"] == "/local/ecco/ecco-fold-card.js" and asset[0]["destination"] == "/config/www/ecco/ecco-fold-card.js" and asset[0]["resource_registration"] == "manual"
      and (REPO / asset[0]["source"]).is_file())
check("the fold's header comment is in the Production dashboard and names the card", "custom:ecco-fold-card (UI4)" in prod_text.split("button_card_templates:")[0])

# ------------------------------------------------------------------------------------------------------------------------------
print("[10b] VD-03: no health state sits in a fold; the inverter's state, warning and fault are shown by an OPEN tile (independent review of 15 Dec 2026)")
# Owner direction: no health or alert state may sit in a closed fold. Before: the folded Electrical detail tile printed the inverter's system state (Normal, Alarm, Fault) and it was the ONLY place on the
# Production dashboard that did. The state is out of the folded copy, and the System Health page has its own open Inverter tile (state, warning, fault).
# H-02 (independent review of 16 Dec 2026): the pattern is spelled as two lists, and the Fold card (frontend/ecco-fold-card, HEALTH_DOMAINS and HEALTH_NAME_PARTS) spells the same two lists; a check below
# compares them name for name, so that the card's runtime rule and this build-time rule cannot drift apart. Change them together.
HEALTH_DOMAINS = ("binary_sensor", "sensor", "input_boolean", "input_text", "switch", "event", "update")
HEALTH_NAME_PARTS = ("inverter_system_state", "inverter_warning", "inverter_fault", "alarm", "fault", "warning", "alert", "health", "latch", "recovery",
                     "rtc_stall", "ntp_synced", "telemetry_online", "configuration_online", "read_failures", "grid_connected", "deadman", "supervision", "stop_owed", "problem", "error")
HEALTH_ID = re.compile(r"\b(?:" + "|".join(HEALTH_DOMAINS) + r")\.[a-z0-9_]*(?:" + "|".join(HEALTH_NAME_PARTS) + r")[a-z0-9_]*")
def health_ids(card) -> set:
    return set(HEALTH_ID.findall(yaml.safe_dump(card)))
fold_health = {f["title"]: sorted(set().union(*[health_ids(c) for c in f["cards"]])) for f in folds}
check("VD-03 FAILS-BEFORE: no entity that carries a health, alarm, fault, warning or alert state sits inside any fold of any Production view", all(not ids for ids in fold_health.values()), str(fold_health))
check("VD-03: the Geek dashboard has no fold at all, so no health state can sit in one there either", "custom:ecco-fold-card" not in geek_text and not [c for v in geek["views"] for sec in v["sections"] for c in sec["cards"] if c.get("type") == "custom:ecco-fold-card"])
legacy_electrical = "\n".join(src.card(B.V_OVERVIEW, 7, 0))
check("VD-03: the check can fail: the UNEDITED legacy Electrical detail tile carries the inverter system state (the very thing 9a8ef71 folded), and a synthetic fold with a fault, a latch, an alert or a recovery entity is caught",
      "sensor.ecco_clock_dongle_ecco_inverter_system_state" in HEALTH_ID.findall(legacy_electrical)
      and all(health_ids({"type": "custom:button-card", "custom_fields": {"x": f"states['{e}']"}}) == {e} for e in ("sensor.ecco_clock_dongle_ecco_inverter_fault", "sensor.ecco_clock_dongle_ecco_inverter_warning", "binary_sensor.ecco_recovery_latch", "binary_sensor.ecco_alert_active", "sensor.ecco_recovery_banner")))
fold_electrical = next(c for f in folds for c in f["cards"] if c.get("name") == "Electrical detail")
check("VD-03: the folded Electrical detail tile still shows the inverter OUTPUT (its power), without the state", "ecco_inverter_output_power" in yaml.safe_dump(fold_electrical) and "inverter_system_state" not in yaml.safe_dump(fold_electrical)
      and "'Inverter output'" in fold_electrical["custom_fields"]["body"] and "Inverter output / state" not in fold_electrical["custom_fields"]["body"])
inv = sh_top[3]
INV_IDS = ("sensor.ecco_clock_dongle_ecco_inverter_system_state", "sensor.ecco_clock_dongle_ecco_inverter_warning", "sensor.ecco_clock_dongle_ecco_inverter_fault")
check("VD-03: the Inverter tile is OPEN (a top-level card of the System Health view, before the fold), display only (tap none), reads the three inverter entities and nothing else",
      inv["type"] == "custom:button-card" and inv["name"] == "Inverter" and inv["tap_action"] == {"action": "none"} and "hold_action" not in inv and "double_tap_action" not in inv
      and all(i in inv["custom_fields"]["inverter"] for i in INV_IDS) and sorted(set(re.findall(r"(?:sensor|binary_sensor)\.[a-z0-9_]+", inv["custom_fields"]["inverter"]))) == sorted(INV_IDS)
      and [c.get("name") for c in sh_top if c.get("type") == "custom:button-card"] == ["System Health", "Inverter"])
check("VD-03: the Inverter tile is nowhere inside a fold and no other Production view repeats it", "Inverter" not in [c.get("name") for f in folds for c in f["cards"]]
      and sum(1 for v in prod["views"] for sec in v["sections"] for c in sec["cards"] if c.get("name") == "Inverter") == 1)
check("VD-03: the Inverter tile text carries no comment line (Home Assistant folds the lines of a block scalar into one line, so a // comment would swallow the code) and no service, navigation or script that acts",
      not re.search(r"(?m)^\s*//", inv["custom_fields"]["inverter"]) and "//" not in inv["custom_fields"]["inverter"].replace("://", "") and not py_blockers(inv))
if NODE:
    JS_RUN = ("let s=''; for await (const c of process.stdin) s+=c; const j=JSON.parse(s); const f=new Function('states', j.body); "
              "console.log(JSON.stringify(j.cases.map(c=>f(Object.fromEntries(Object.entries(c).map(([k,v])=>[k,{state:v}]))))))")
    body = inv["custom_fields"]["inverter"].strip()
    assert body.startswith("[[[") and body.endswith("]]]")
    S_, W_, F_ = INV_IDS
    cases = [
        {S_: "Normal", W_: "00000000", F_: "0000000000000000"},                 # 0 normal, no warning, no fault
        {S_: "Alarm", W_: "00000000", F_: "0000000000000000"},                  # 1 alarm
        {S_: "Fault", W_: "00000000", F_: "0000000000000000"},                  # 2 fault
        {S_: "Normal", W_: "00000004", F_: "0000000000000000"},                 # 3 a warning code
        {S_: "Normal", W_: "00000000", F_: "0000000000000010"},                 # 4 a fault code
        {S_: "unavailable", W_: "unknown", F_: "unavailable"},                  # 5 nothing can be read
        {},                                                                      # 6 the entities do not exist
        {S_: "Standby", W_: "00000000", F_: "0000000000000000"},                # 7 another state
        {S_: "Normal", W_: "<script>x</script>", F_: "0000000000000000"},       # 8 hostile text
        # H-05: the firmware's OWN words (register 59: standby, self-check, normal, alarm, fault, and "unknown (n)" for a code it does not know)
        {S_: "normal", W_: "00000000", F_: "0000000000000000"},                 # 9
        {S_: "alarm", W_: "00000000", F_: "0000000000000000"},                  # 10
        {S_: "fault", W_: "00000000", F_: "0000000000000000"},                  # 11
        {S_: "standby", W_: "00000000", F_: "0000000000000000"},                # 12
        {S_: "self-check", W_: "00000000", F_: "0000000000000000"},             # 13
        {S_: "unknown (5)", W_: "00000000", F_: "0000000000000000"},            # 14
        {S_: "unknown (65535)", W_: "00000000", F_: "0000000000000000"},        # 15
        {S_: "unknown (x<b>)", W_: "00000000", F_: "0000000000000000"},         # 16 not a code: neutralised as before
    ]
    pr = subprocess.run([NODE, "--input-type=module", "-e", JS_RUN], input=json.dumps({"body": body[3:-3], "cases": cases}).encode("utf-8"), capture_output=True, timeout=60)
    check("VD-03: the Inverter tile's script runs under node for every case without an error", pr.returncode == 0, pr.stderr.decode("utf-8", "replace")[:300])
    out = json.loads(pr.stdout.decode("utf-8")) if pr.returncode == 0 else [""] * len(cases)
    G_, R_, A_ = "background:#39d27a", "background:#ff6376", "background:#ffbd3d"
    cnt = lambda s, c: s.count(c)
    check("VD-03: normal, no warning, no fault: three green rows reading Normal, None, None", cnt(out[0], G_) == 3 and cnt(out[0], R_) == 0 and cnt(out[0], A_) == 0 and ">Normal<" in out[0] and out[0].count(">None<") == 2, out[0][:200])
    check("VD-03: an Alarm and a Fault state are red and say so", all(cnt(out[i], R_) == 1 and cnt(out[i], G_) == 2 for i in (1, 2)) and ">Alarm<" in out[1] and ">Fault<" in out[2], str([cnt(out[i], R_) for i in (1, 2)]))
    check("VD-03: a warning code that is not zero is red with the code, and so is a fault code", cnt(out[3], R_) == 1 and ">Code 00000004<" in out[3] and cnt(out[4], R_) == 1 and ">Code 0000000000000010<" in out[4])
    check("VD-03: an unreadable inverter (unavailable, unknown or absent) reads Unknown in amber on all three rows and is NEVER drawn as a fault (owner direction 1 of 14 Dec 2026)",
          all(cnt(out[i], A_) == 3 and cnt(out[i], R_) == 0 and cnt(out[i], G_) == 0 and out[i].count(">Unknown<") == 3 for i in (5, 6)), out[5][:200])
    check("VD-03: another state word (Standby) is amber, not red and not green; hostile text is neutralised", cnt(out[7], A_) == 1 and cnt(out[7], R_) == 0 and ">Standby<" in out[7] and "<script" not in out[8] and "Code" in out[8] and cnt(out[8], R_) == 1, out[8][:260])
    check("H-05 FAILS-BEFORE: the firmware's own words are shown in title case: normal is Normal (green), alarm is Alarm and fault is Fault (red), standby is Standby and self-check is Self-check (amber); none in lowercase",
          ">Normal<" in out[9] and cnt(out[9], G_) == 3 and ">Alarm<" in out[10] and cnt(out[10], R_) == 1 and cnt(out[10], G_) == 2 and ">Fault<" in out[11] and cnt(out[11], R_) == 1 and cnt(out[11], G_) == 2
          and ">Standby<" in out[12] and cnt(out[12], A_) == 1 and cnt(out[12], R_) == 0 and ">Self-check<" in out[13] and cnt(out[13], A_) == 1 and cnt(out[13], R_) == 0
          and not any(w in o for o in out[9:14] for w in (">normal<", ">alarm<", ">fault<", ">standby<", ">self-check<")), str([o[:140] for o in out[9:14]]))
    check("H-05 FAILS-BEFORE: unknown (n) keeps its digits, is amber and carries no question mark: unknown (5) is Unknown (5) (it was 'unknown ?5?'), unknown (65535) is Unknown (65535)",
          ">Unknown (5)<" in out[14] and ">Unknown (65535)<" in out[15] and cnt(out[14], A_) == 1 and cnt(out[14], R_) == 0 and "?" not in out[14] and "?" not in out[15], out[14][:200])
    check("H-05: text that is not in the firmware's vocabulary is still neutralised (no tag survives, a character outside letters, digits, space, dot, underscore, brackets and hyphen becomes a question mark)",
          "<b>" not in out[16] and "?" in out[16] and cnt(out[16], A_) == 1, out[16][:200])

# H-02 (independent review of 16 Dec 2026): the Fold card refuses a health tile by itself, with the SAME two lists as this test
if NODE:
    JS_HEALTH = ("const m = await import(process.argv[1]); let s=''; for await (const c of process.stdin) s+=c; const j=JSON.parse(s); "
                 "console.log(JSON.stringify({d:[...m.HEALTH_DOMAINS], n:[...m.HEALTH_NAME_PARTS], hit:j.texts.map(t=>m.healthEntityIn(t)), refused:j.cards.map(c=>m.foldBlockers(c).length>0), reasons:j.cards.map(c=>m.foldBlockers(c).join(' | '))}))")
    legacy_tile = legacy_card(B.V_OVERVIEW, 7, 0)
    synthetic = [{"type": "markdown", "content": "{{ states('binary_sensor.ecco_recovery_latch') }}"},
                 {"type": "custom:button-card", "entity": "binary_sensor.ecco_alert_active", "tap_action": {"action": "none"}},
                 {"type": "custom:button-card", "entity": "sensor.ecco_clock_dongle_ecco_inverter_fault", "tap_action": {"action": "more-info"}}]
    texts = [yaml.safe_dump(legacy_tile)] + [yaml.safe_dump(c) for f in folds for c in f["cards"]] + [yaml.safe_dump(c) for c in synthetic] \
        + ["sensor.ecco_example_battery_soc", "light.example_alarm", "button.example_alert", "x binary_sensor.ecco_planned_stop_owed y", "sensor.", "", "update.ecco_firmware_error_count"]
    p2 = subprocess.run([NODE, "--input-type=module", "-e", JS_HEALTH, FOLD_JS], input=json.dumps({"texts": texts, "cards": [legacy_tile] + synthetic + [c for f in folds for c in f["cards"]]}).encode("utf-8"), capture_output=True, timeout=60)
    check("H-02: the Fold card's health rule runs under node without an error (it exports its two lists and healthEntityIn)", p2.returncode == 0, p2.stderr.decode("utf-8", "replace")[:300])
    h = json.loads(p2.stdout.decode("utf-8")) if p2.returncode == 0 else {"d": [], "n": [], "hit": [], "refused": [], "reasons": []}
    check("H-02 FAILS-BEFORE: the Fold card's two lists are this test's two lists, name for name and in order (the runtime rule and the build-time rule cannot drift apart)",
          h["d"] == list(HEALTH_DOMAINS) and h["n"] == list(HEALTH_NAME_PARTS), str((h["d"], h["n"])))
    py_hits = [(HEALTH_ID.search(t).group(0) if HEALTH_ID.search(t) else None) for t in texts]
    check("H-02: on every generated fold tile, the unedited legacy Electrical detail tile, the reviewer's three tiles and eight plain texts, the card names the same first entity as this test's pattern",
          h["hit"] == py_hits and py_hits[0] == "sensor.ecco_clock_dongle_ecco_inverter_system_state", str(list(zip(h["hit"], py_hits))[:6]))
    n_cards = 1 + len(synthetic)
    check("H-02 FAILS-BEFORE: the card refuses the unedited legacy Electrical detail tile (it names the inverter system state) and the reviewer's three tiles (recovery latch, alert, inverter fault), each with the reason",
          h["refused"][:n_cards] == [True] * n_cards and all("carries a health, alarm, fault, warning, latch or alert state" in r for r in h["reasons"][:n_cards]), str(h["reasons"][:n_cards]))
    check("H-02: and it still folds EVERY tile of both generated folds (none of them names a health entity)", h["refused"][n_cards:] == [False] * len([c for f in folds for c in f["cards"]]), str(h["refused"][n_cards:]))

# ------------------------------------------------------------------------------------------------------------------------------
print("[11] HA7: the four phone folds (the owner's final dashboard decision of 16 Dec 2026) and what is never inside one")
# the four panels fold on a phone through the CARDS' own option `phone_fold: true` (opt-in per card instance): the Gentle WHY panel (the Charging card of the Gentle view), the Exporting start panel (the
# Exporting card), the guarded TOU editor (the TOU card of Settings and Scheduling) and the weather card with the dampening tile (the Phone Fold card). Nothing else carries the option.
pf_cards = []
walk(prod["views"], lambda m: pf_cards.append(m) if m.get("phone_fold") is not None else None)
check("exactly four cards carry phone_fold in Production: the Gentle view's Charging card, the Exporting card and the TOU card (all `true`); the Phone Fold card needs no option (it is the fold)",
      sorted((c["type"], c.get("view", "")) for c in pf_cards) == [("custom:ecco-charging-card", "gentle"), ("custom:ecco-exporting-card", ""), ("custom:ecco-tou-settings-card", "")] and all(c["phone_fold"] is True for c in pf_cards), str([(c["type"], c.get("view")) for c in pf_cards]))
gentle_cc = [c for c in charging_cards if c.get("view") == "gentle"]
check("the Charging cards of the other views (Tonight, the master, Settings) and every strategy, controls and chart card carry no phone_fold: only the WHY panel of the Gentle view folds",
      len(gentle_cc) == 1 and gentle_cc[0].get("phone_fold") is True and not [c for c in charging_cards if c.get("view") != "gentle" and "phone_fold" in c])
check("the Geek dashboard and the installed Overview carry no phone_fold at all (the options are opt-in, so their TOU, weather and Charging cards are drawn exactly as before at every width)",
      "phone_fold" not in geek_text and "phone_fold" not in legacy_text and "ecco-phone-fold-card" not in geek_text and "ecco-phone-fold-card" not in legacy_text)
tou_prod = [c for c in pf_cards if c["type"] == "custom:ecco-tou-settings-card"][0]
tou_legacy = legacy_card(B.V_ADVANCED, 6, 1)
check("the Production TOU card is the legacy card with exactly ONE declared line added (phone_fold: true), so its entity prefix, title and grid options are as before",
      {k: v for k, v in tou_prod.items() if k != "phone_fold"} == tou_legacy and set(B.PHONE_FOLD_EDITS) == {(B.V_ADVANCED, 6, 1)} and B.PHONE_FOLD_EDITS[(B.V_ADVANCED, 6, 1)][0][2] == 1
      and "\n".join(B.phone_folded_lines(src, (B.V_ADVANCED, 6, 1))).count("phone_fold: true") == 1 and "\n".join(src.card(B.V_ADVANCED, 6, 1)).count("phone_fold") == 0)
check("the same legacy TOU card, unedited, is in the Geek dashboard (Inverter / Advanced): that page is not folded", "\n".join(src.card(B.V_ADVANCED, 6, 1)) in geek_text)
pfc = [c for v in prod["views"] for sec in v["sections"] for c in sec["cards"] if c.get("type") == "custom:ecco-phone-fold-card"]
check("exactly one Phone Fold card, on the Intelligence view, as the only card of its section; it hosts the weather card (the legacy text) and the dampening entities card and nothing else",
      len(pfc) == 1 and prod["views"][3]["sections"][2]["cards"] == pfc and [c["type"] for c in pfc[0]["cards"]] == ["custom:ecco-weather-solar-card", "entities"]
      and pfc[0]["cards"][0] == legacy_card(B.V_OVERVIEW, 3, 2) and pfc[0]["cards"][1]["entities"] == [{"type": "simple-entity", "entity": e, "name": B.friendly(e)} for e in B.FORECAST])
check("the Phone Fold card names the weather entity the weather card reads and the dampening factor its tile shows, and is configured full width",
      pfc[0]["weather"] == "weather.forecast_home" and pfc[0]["dampening"] == "sensor.ecco_intent_pv_dampening" and pfc[0]["dampening"] == B.FORECAST[0] and pfc[0]["grid_options"] == {"columns": "full", "rows": "auto"}
      and set(pfc[0]) == {"type", "title", "contents", "weather", "dampening", "grid_options", "cards"})
FOLD_PF = (REPO / "frontend" / "ecco-phone-fold-card" / "src" / "model.ts").read_text(encoding="utf-8")
pf_known = set(re.findall(r'"([a-z_]+)"', re.search(r"const KNOWN = new Set\(\[(.*?)\.\.\.WRAPPER_OPTIONS\]\)", FOLD_PF, re.S).group(1)))
pf_wrapper = set(re.findall(r'"([a-z_]+)"', re.search(r"export const WRAPPER_OPTIONS: readonly string\[\] = \[(.*?)\]", FOLD_PF, re.S).group(1)))
WEA_SRC = (REPO / "frontend" / "ecco-weather-solar-card" / "src" / "model.ts").read_text(encoding="utf-8")
wea_default = re.search(r'export const DEFAULT_ENTITIES: EntityConfig = \{\s*weather: "([a-z_.]+)"', WEA_SRC)
check("HA8 (VH3-04): the hosted weather card (daily_compact, no entities override) reads the same weather entity the Phone Fold card checks for freshness: its default weather entity equals the wrapper's `weather`; the weather card's `entities` mapping is empty here",
      wea_default is not None and wea_default.group(1) == pfc[0]["weather"] and "entities" not in pfc[0]["cards"][0] and pfc[0]["cards"][0].get("layout") == "daily_compact")
check("every key of the Phone Fold card in the dashboard is one its own validator knows (its own keys, or the options of Home Assistant's card wrapper)", set(pfc[0]) <= pf_known | pf_wrapper and "grid_options" in pf_wrapper, str(set(pfc[0]) - pf_known - pf_wrapper))
# R4: nothing that carries a health, alarm, fault, warning, latch or alert state sits inside a phone fold, and the strip and STOP GRID CHARGING are never inside one
pf_health = health_ids(pfc[0])
check("R4 FAILS-BEFORE: no entity that carries a health, alarm, fault, warning, latch or alert state sits inside the Phone Fold card (the same two name lists as the Fold card; the check can fail: see below)", not pf_health, str(pf_health))
check("R4: the check can fail: the same Phone Fold card with a recovery latch row or an inverter fault row added is caught", health_ids({**pfc[0], "cards": pfc[0]["cards"] + [{"type": "entities", "entities": ["binary_sensor.ecco_recovery_latch", "sensor.ecco_clock_dongle_ecco_inverter_fault"]}]}) == {"binary_sensor.ecco_recovery_latch", "sensor.ecco_clock_dongle_ecco_inverter_fault"})
check("R4: the Phone Fold card hosts no ECCO card but the weather card, no control and no action key: a display tile and a read-only entities card, and no tap, hold or service key anywhere inside it",
      not [c["type"] for c in pfc[0]["cards"] if c["type"].startswith("custom:ecco-") and c["type"] != "custom:ecco-weather-solar-card"]
      and not re.search(r"tap_action|hold_action|perform_action|service|confirmation|navigation_path|url_path", yaml.safe_dump(pfc[0])) and all(e["type"] == "simple-entity" for e in pfc[0]["cards"][1]["entities"]))
check("R4: every Production view still STARTS with the status strip (STOP GRID CHARGING, always visible) and the strip is never inside a Phone Fold or Fold card",
      all(v["sections"][0]["cards"][0]["type"] == "custom:ecco-status-strip-card" for v in prod["views"]) and "custom:ecco-status-strip-card" not in yaml.safe_dump(pfc[0]) and "custom:ecco-status-strip-card" not in yaml.safe_dump(folds)
      and len(strips) == 7)
check("R4: the Recovery panel, the inverter alarm tile and the System Health tiles stay where they were (the System Health page and the Geek dashboard are not folded by HA7)",
      "custom:ecco-recovery-panel-card" not in prod_text and [c.get("type") for c in sh_top] == ["custom:ecco-status-strip-card", "heading", "custom:button-card", "custom:button-card", "custom:ecco-fold-card"])
if NODE:
    # the Phone Fold card's own validator accepts the generated configuration (run under node: the TypeScript source is read with type stripping, as the card's tests do)
    JS_PF = "const m = await import(process.argv[1]); let s=''; for await (const c of process.stdin) s+=c; const j=JSON.parse(s); console.log(JSON.stringify({ok: (()=>{ try { const c = m.normaliseConfig(j.cfg); return [c.cards.length, c.weather, c.dampening, c.staleHours, c.tiles]; } catch (e) { return String(e); } })()}))"
    pp = subprocess.run([NODE, "--input-type=module", "-e", JS_PF, (REPO / "frontend" / "ecco-phone-fold-card" / "src" / "model.ts").as_uri()], input=json.dumps({"cfg": pfc[0]}).encode("utf-8"), capture_output=True, timeout=60)
    check("the Phone Fold card's validator runs under node over the generated card without an error", pp.returncode == 0, pp.stderr.decode("utf-8", "replace")[:300])
    r_pf = json.loads(pp.stdout.decode("utf-8")) if pp.returncode == 0 else {"ok": "none"}
    check("... and accepts it (two hosted cards, the weather entity, the dampening factor, the weather card's own 3 h limit, and (HA8, VH3-04) the other entities the hosted tile shows, read from the hosted cards' own configuration: the latest-finish and dump-window intent sensors)",
          r_pf["ok"] == [2, "weather.forecast_home", "sensor.ecco_intent_pv_dampening", 3, list(B.FORECAST[1:])] and list(B.FORECAST[1:]) == ["sensor.ecco_intent_tonight_latest_finish", "sensor.ecco_intent_dump_window"], str(r_pf))
man11 = yaml.safe_load((REPO / "deployment" / "ha-manifest.yaml").read_text(encoding="utf-8"))
asset_pf = [a for a in man11["frontend_assets"] if a["source"] == "frontend/ecco-phone-fold-card/dist/ecco-phone-fold-card.js"]
check("the Phone Fold card is registered in the deployment manifest (without its resource the Intelligence weather section would not be drawn), manual registration, and its bundle exists",
      len(asset_pf) == 1 and asset_pf[0]["resource_url"] == "/local/ecco/ecco-phone-fold-card.js" and asset_pf[0]["destination"] == "/config/www/ecco/ecco-phone-fold-card.js" and asset_pf[0]["resource_registration"] == "manual"
      and (REPO / asset_pf[0]["source"]).is_file())
check("the dashboards header names the folds and the Phone Fold resource", "custom:ecco-phone-fold-card" in prod_text and "phone" in prod_text.split("button_card_templates:")[0].lower())

# ------------------------------------------------------------------------------------------------------------------------------
print("[12] UI5 (19 Dec 2026): the consolidated dashboard package: focus pages, display hold, start conditions, one tariff view, Settings arrangement, the Clock row")
# --- (a) the four shell pages name a focus and the pins they want; the keys are the shell's own (read from its source), nothing else is written, and the Power flow page keeps the chart as its ONLY dock ---
SHELL_SRC = (REPO / "frontend" / SHELL_CFG).read_text(encoding="utf-8")
focus_enum = ts_list(SHELL_CFG, "FOCUSES")
pin_enum = ts_list(SHELL_CFG, "PIN_KEYS")
chrome_keys = re.findall(r'"([a-z_]+)"', re.search(r"for \(const k of Object\.keys\(raw\.chrome\)\) if \(!\[(.*?)\]\.includes\(k\)\)", SHELL_SRC).group(1))
check("the shell's own lists are read from its source: five focus names, five pin names, the chrome keys aura, pins and dim_routes",
      focus_enum == ["full", "battery", "grid", "solar", "panorama"] and pin_enum == ["home", "solar", "battery", "grid", "forecast"] and chrome_keys == ["aura", "pins", "dim_routes"], str((focus_enum, pin_enum, chrome_keys)))
by_mode = {c["mode"]: c for c in shells}
check("the four shells name these focus views and this chrome, exactly: Gentle battery with the aura, Charge and export grid with the battery and grid pins, Intelligence solar with the forecast pin, Power flow panorama with no pin",
      {m: (c.get("focus"), c.get("chrome")) for m, c in by_mode.items()} == {"gentle": ("battery", {"aura": True}), "masters": ("grid", {"pins": ["battery", "grid"]}),
                                                                           "strategy": ("solar", {"pins": ["forecast"]}), "history": ("panorama", {"pins": []})}, str({m: (c.get("focus"), c.get("chrome")) for m, c in by_mode.items()}))
check("every focus is one the shell knows, never `full` spelled out; every chrome key and pin is the shell's own; no shell carries a scene.profile key (the default picks the private profile when it is registered, else the generic scene)",
      all(c["focus"] in focus_enum and c["focus"] != "full" and set(c["chrome"]) <= set(chrome_keys) and set(c["chrome"].get("pins", [])) <= set(pin_enum) and "profile" not in c["scene"] for c in shells))
check("Power flow: the panorama shell keeps the chart as its ONLY dock and shows no pin; the data-status line stays the legacy card below it",
      len(by_mode["history"]["docks"]) == 1 and by_mode["history"]["docks"][0]["type"] == "custom:ecco-power-flow-chart-card" and by_mode["history"]["chrome"]["pins"] == [])
check("the grid page keeps the grid pin (its pins are exactly battery and grid); the shell itself never hides a grid outage or an unreadable grid pin, whatever the page asks for (shell tests)",
      by_mode["masters"]["chrome"]["pins"] == ["battery", "grid"])
# --- (b) hide_chips: only the main page's strip, only the two chips the strip allows ---
hideable = card_keys("ecco-status-strip-card/ecco-status-strip-card.js", "HIDEABLE_CHIPS")
check("the strip's own list of hideable chips is read from its source: tonight and intent", hideable == ["tonight", "intent"], str(hideable))
hide_by_view = [v["sections"][0]["cards"][0].get("hide_chips") for v in prod["views"]]
check("hide_chips: exactly the main page's strip (view 0) carries it, as [tonight, intent]; the other six strips and the four Geek strips carry none (no readiness, hold, inhibit, alert or grid chip can be hidden anywhere)",
      hide_by_view == [["tonight", "intent"]] + [None] * 6 and set(hide_by_view[0]) <= set(hideable) and all("hide_chips" not in s for s in geek_strips) and prod_text.count("hide_chips:") == 1 and "hide_chips" not in geek_text)
# --- (c) the display hold: the strip and the Gentle charging cards draw the twins; every gate, kit, alert and recovery reading stays raw ---
TWINS = {"readiness": "sensor.ecco_readiness_gentle_display", "readiness_blockers": "sensor.ecco_readiness_gentle_blockers_display", "start_inhibit": "sensor.ecco_start_inhibit_display"}
RAW = {"readiness": "sensor.ecco_readiness_gentle", "readiness_blockers": "sensor.ecco_readiness_gentle_blockers", "start_inhibit": "sensor.ecco_clock_dongle_ecco_start_inhibit"}
check("display hold: every status strip (Production and Geek) reads the three display twins for readiness, readiness_blockers and start_inhibit, and the other strip keys are unchanged",
      all({k: s["entities"][k] for k in TWINS} == TWINS for s in strips + geek_strips) and all(s["entities"][k] != RAW[k] for s in strips for k in TWINS) and len(strips[0]["entities"]) == len(B.STRIP_ENTITIES) == len(strip_keys))
check("display hold: every shell reads the same twins through its strip_entities alias, and every Charging card (Tonight, Gentle, master, the two Settings parts) names the three twins in its own `gentle:` block (the card's own override keys), written once and aliased",
      all(c["strip_entities"] == strips[0]["entities"] for c in shells) and len(charging_cards) == 5 and all(c.get("gentle") == TWINS for c in charging_cards) and prod_text.count("&gentle_display") == 1 and prod_text.count("*gentle_display") == 4)
gentle_id_keys = ts_list("ecco-charging-card/src/model/ids.ts", "GENTLE_ID_KEYS")
check("display hold: the `gentle:` keys are keys the Charging card's id table knows (read from its source)", set(TWINS) <= set(gentle_id_keys), str(gentle_id_keys))
fp_card = [c for c in charging_cards if "free_power" in c][0]
check("display hold: the Free Power and Dump to Grid kits read the RAW start inhibit (they deliberately ignore a profile mismatch and keep every other hold), and the Controls card reads it raw too",
      fp_card["sources"]["start_inhibit"] == RAW["start_inhibit"] and exporting_cards[0]["sources"]["start_inhibit"] == RAW["start_inhibit"] and controls[0]["sources"]["start_inhibit"] == RAW["start_inhibit"])
check("display hold: the Geek dashboard's readiness list still reads the RAW readiness and blockers, and no Geek card other than the shared strip names a display twin; the Recovery panel is unchanged",
      "entity: sensor.ecco_readiness_gentle\n" in geek_text and "entity: sensor.ecco_readiness_gentle_blockers\n" in geek_text
      and geek_text.count("_display") == 3 and not [k for k, v in panels[0]["entities"].items() if str(v).endswith("_display")])
check("display hold: the three twins are in the contract by unique id of the package that defines them, and nothing else on either dashboard ends in _display",
      all(i.split(".", 1)[1] in package_uids for i in TWINS.values()) and sorted(set(re.findall(r"(?:sensor|binary_sensor)\.[a-z0-9_]+_display\b", prod_text + geek_text))) == sorted(TWINS.values()))
# --- (d) the start conditions of the Ready badges ---
GATE_KEYS = ["telemetry_online", "configuration_online", "time_trusted", "rtc_correction", "manual_write"]
gates_cfg = fp_card["sources"].get("gates", {})
check("start conditions: the Charging master head names the five gates (telemetry, configuration readback, trusted clock, clock correction, manual write), each an entity id, the dongle ones through the device slug",
      list(gates_cfg) == GATE_KEYS and all(re.fullmatch(r"binary_sensor\.[a-z0-9_]+", v) for v in gates_cfg.values()) and gates_cfg["time_trusted"] == "binary_sensor.ecco_time_trusted_for_leases"
      and all(gates_cfg[k].startswith("binary_sensor.ecco_clock_dongle_") for k in GATE_KEYS if k != "time_trusted"), str(gates_cfg))
check("start conditions: the Exporting card names the dongle (`device`, the same slug as the Charging card) and the same five gates as flat sources",
      exporting_cards[0].get("device") == fp_card["device"] == "ecco_clock_dongle" and {k: exporting_cards[0]["sources"].get(k) for k in GATE_KEYS} == gates_cfg)
check("start conditions: the Home Assistant start gate is NOT named anywhere (its package, ecco_start_gate.yaml, is listed in deployment/ha-manifest.yaml as NOT installed, so naming it would hold every start for ever); add the key only together with that package",
      "start_gate" not in prod_text and "ecco_charge_start_allowed" not in prod_text and "ecco_export_start_allowed" not in prod_text
      and "ecco_start_gate.yaml" in (REPO / "deployment" / "ha-manifest.yaml").read_text(encoding="utf-8") and "NOT installed" in (REPO / "deployment" / "ha-manifest.yaml").read_text(encoding="utf-8").split("ecco_start_gate.yaml")[0].rsplit("Start gate - sgt1", 1)[-1])
# --- (e) the strategy cards read tomorrow's price entities ---
check("strategy: the shared mapping carries tariff_ready, next_day_min_rate and next_day_max_rate (tomorrow's cost prices only when the whole day is published), and every strategy card of the file shares that one mapping",
      {k: strategy_cards_all[0]["entities"].get(k) for k in ("tariff_ready", "next_day_min_rate", "next_day_max_rate")}
      == {"tariff_ready": "binary_sensor.ecco_next_day_tariff_ready", "next_day_min_rate": "sensor.ecco_next_day_minimum_import_rate", "next_day_max_rate": "sensor.ecco_next_day_maximum_import_rate"}
      and all(c["entities"] == strategy_cards_all[0]["entities"] for c in strategy_cards_all) and len(strategy_cards_all) == 5)
# --- (e2) 23 Dec 2026 (ramp23): the five optional Gentle keys of the strategy card are WIRED, with exactly the right ids, on every strategy card. An unwired gentle_readiness_held silently brings back the 5 second "not ready" flicker every minute
GENTLE_KEYS = {"gentle_automation": "input_boolean.ecco_gentle_automation_enabled", "gentle_unattended": "input_boolean.ecco_gentle_unattended_allowed",
               "gentle_readiness": "sensor.ecco_readiness_gentle", "gentle_readiness_held": "sensor.ecco_readiness_gentle_display", "gentle_scheduler": "automation.ecco_gentle_nightly_start"}
check("strategy: every strategy card wires the five Gentle keys with exactly these ids (gentle_readiness the RAW readiness sensor, never the _display twin; gentle_readiness_held the _display twin) and still names gentle_auto_inputs",
      len(strategy_cards_all) == 5 and all({k: c["entities"].get(k) for k in GENTLE_KEYS} == GENTLE_KEYS and c["entities"].get("gentle_auto_inputs") == "sensor.ecco_gentle_auto_inputs" for c in strategy_cards_all),
      str([{k: c["entities"].get(k) for k in GENTLE_KEYS} for c in strategy_cards_all][:1]))
check("strategy: the five keys are in the generated Production file text, in the one shared strategy mapping (anchor strategy_entities), and gentle_readiness is not the _display sensor",
      all(f"{k}: {v}" in prod_text for k, v in GENTLE_KEYS.items()) and prod_text.count("gentle_readiness_held: sensor.ecco_readiness_gentle_display") == 1 and "gentle_readiness: sensor.ecco_readiness_gentle_display" not in prod_text)
# --- (e3) the Exporting card's four export-limit sources: wired exactly as the generator's switch says (off until the coordinator has read both gate sensors live)
LIMIT_IDS = {"limits_state": "sensor.ecco_dump_limits_state", "ceiling_assessment": "sensor.ecco_dump_ceiling_assessment", "schedule_power_cap": "sensor.ecco_schedule_dump_power_cap", "schedule_gate": "sensor.ecco_schedule_gate_dump"}
ts_limits = (REPO / "frontend" / "ecco-exporting-card" / "src" / "model" / "limits.ts").read_text(encoding="utf-8")
check("exporting: the generator's four limit sources are exactly the card's LIMIT_SOURCE_IDS (a rename in the card cannot slip past the dashboard)",
      B.EXPORTING_LIMIT_SOURCES == LIMIT_IDS and all(f'{k}: "{v}"' in ts_limits for k, v in LIMIT_IDS.items()) and isinstance(B.WIRE_EXPORTING_LIMIT_SOURCES, bool))
check("exporting: the four limit sources are wired on the Exporting card exactly when WIRE_EXPORTING_LIMIT_SOURCES is True (all four with these ids), and on no card when it is False (an unread gate sensor would hold every Dump arm)",
      all(({k: exporting_cards[0]["sources"].get(k) for k in LIMIT_IDS} == LIMIT_IDS) if B.WIRE_EXPORTING_LIMIT_SOURCES else all(k not in exporting_cards[0]["sources"] for k in LIMIT_IDS) for _ in [0]),
      str({k: exporting_cards[0]["sources"].get(k) for k in LIMIT_IDS}))
# --- (f) ONE tariff view ---
all_cards = [c for v in prod["views"] for sec in v["sections"] for c in sec["cards"]] + [c for f in folds for c in f["cards"]]
names = [c.get("name") for c in all_cards]
check("ONE tariff view: the separate Tariff now tile is gone from Production (and was never in Geek); Octopus Tariff Intelligence is there once, folded, and the Coming up variants and the rates chart are still there",
      "Tariff now" not in names and names.count("Octopus Tariff Intelligence") == 1 and names.count("Coming up") == 2 and "name: Tariff now" not in prod_text and "name: Tariff now" not in geek_text
      and (B.V_OVERVIEW, 3, 3) in B.RETIRED and (B.V_OVERVIEW, 3, 3) not in B.FOLDED and "Tariff now" in "\n".join(src.card(B.V_OVERVIEW, 3, 3)), str(names))
tariff_tile = next(c for f in folds for c in f["cards"] if c.get("name") == "Octopus Tariff Intelligence")
tbody = tariff_tile["custom_fields"]["body"].strip()
check("ONE tariff view: the tile still shows import and export now, the band, the spread, today's cheapest and dearest rate and the next cheap window (everything the retired tile showed)",
      all(w in tbody for w in ("Import now", "Export now", "Tariff band", "Import \u2212 export", "Today's cheap rate", "Today's peak rate", "Next cheap window")))
check("ONE tariff view: the coverage line reads only the two next-day ready flags and nothing else new (two entity ids, display only), and the folded tile carries no health entity",
      sorted(set(re.findall(r"binary_sensor\.[a-z0-9_]+", tbody))) == ["binary_sensor.ecco_next_day_export_tariff_ready", "binary_sensor.ecco_next_day_tariff_ready"] and not health_ids(tariff_tile))
if NODE:
    assert tbody.startswith("[[[") and tbody.endswith("]]]")
    def tariff_state(imp, exp):
        def flag(eid, a):
            return {"entity_id": eid, "state": "off", "attributes": a} if a is not None else {"entity_id": eid, "state": "unavailable", "attributes": {}}
        return {k: v for k, v in {"binary_sensor.ecco_next_day_tariff_ready": flag("binary_sensor.ecco_next_day_tariff_ready", imp),
                                  "binary_sensor.ecco_next_day_export_tariff_ready": flag("binary_sensor.ecco_next_day_export_tariff_ready", exp)}.items()}
    t_cases = [tariff_state({"slot_count": 1, "expected_slots": 48}, {"slot_count": 48, "expected_slots": 48}),
               tariff_state({"slot_count": 48, "expected_slots": 48}, {"slot_count": 46, "expected_slots": 46}),
               tariff_state(None, {"slot_count": 0, "expected_slots": 0}),
               tariff_state({"slot_count": 0, "expected_slots": 48}, None),
               {}]
    JS_STATES = ("let s=''; for await (const c of process.stdin) s+=c; const j=JSON.parse(s); const f=new Function('states', j.body); "
                 "console.log(JSON.stringify(j.cases.map(c=>{ try { return f(c); } catch (e) { return 'ERROR ' + e; } })))")
    pt = subprocess.run([NODE, "--input-type=module", "-e", JS_STATES], input=json.dumps({"body": tbody[3:-3], "cases": t_cases}).encode("utf-8"), capture_output=True, timeout=60)
    check("ONE tariff view: the tile's script runs under node for every case without an error", pt.returncode == 0 and "ERROR" not in pt.stdout.decode("utf-8"), pt.stderr.decode("utf-8", "replace")[:300] + pt.stdout.decode("utf-8", "replace")[:200])
    tout = json.loads(pt.stdout.decode("utf-8")) if pt.returncode == 0 else [""] * len(t_cases)
    line = lambda s: re.search(r"Tomorrow's rates published: ([^<]*)</div>", s).group(1) if re.search(r"Tomorrow's rates published: ([^<]*)</div>", s) else None
    check("ONE tariff view: the line reads 'Import 1 of 48 half-hours, Export 48 of 48.' for a partly published import day and a full export day (the live case of 19 Dec), and says so plainly for a full day, a coarser tariff, a list that cannot be read and an entity that does not exist",
          [line(o) for o in tout] == ["Import 1 of 48 half-hours, Export 48 of 48.", "Import 48 of 48 half-hours, Export 46 of 46.", "Import cannot be read, Export cannot be read.", "Import 0 of 48 half-hours, Export cannot be read.", "Import cannot be read, Export cannot be read."],
          str([line(o) for o in tout]))
    # K1 (F6): the retired Tariff now tile also showed the NEXT HALF-HOUR import rate: the Octopus tile carries it as one more stat box (one more counted fragment)
    def next_state(v):
        d = {"binary_sensor.ecco_next_day_tariff_ready": {"entity_id": "binary_sensor.ecco_next_day_tariff_ready", "state": "on", "attributes": {"slot_count": 48, "expected_slots": 48}}}
        if v is not None:
            d["sensor.ecco_next_import_rate"] = {"entity_id": "sensor.ecco_next_import_rate", "state": v, "attributes": {}}
        return d
    n_cases = [next_state("24.5"), next_state("7.5"), next_state("unknown"), next_state("unavailable"), next_state(""), next_state(None)]
    pn = subprocess.run([NODE, "--input-type=module", "-e", JS_STATES], input=json.dumps({"body": tbody[3:-3], "cases": n_cases}).encode("utf-8"), capture_output=True, timeout=60)
    nout = json.loads(pn.stdout.decode("utf-8")) if pn.returncode == 0 else [""] * len(n_cases)
    box = lambda s: (re.search(r"Next half-hour</div>\s*<div[^>]*>([^<]*)</div>", s) or [None, None])[1]
    check("ONE tariff view (K1, F6): the Octopus tile shows the next half-hour import rate from sensor.ecco_next_import_rate (24.50p, 7.50p), and two dashes, never a price, while it is unknown, unavailable, empty or missing",
          pn.returncode == 0 and [box(o) for o in nout] == ["24.50p", "7.50p", "--", "--", "--", "--"] and tbody.count("sensor.ecco_next_import_rate") == 1 and "import rate" in tbody
          and "repeat(auto-fit,minmax(110px,1fr))" in tbody, str([box(o) for o in nout]) + pn.stderr.decode("utf-8", "replace")[:200])
    check("ONE tariff view (K1, F6): the retirement reason of Tariff now names the next half-hour rate, so nothing the tile showed is lost without a word",
          "NEXT HALF-HOUR import rate" in B.RETIRED[(B.V_OVERVIEW, 3, 3)][1] and "sensor.ecco_next_import_rate" in B.RETIRED[(B.V_OVERVIEW, 3, 3)][1])
# --- (g) Settings and Scheduling: the arrangement, and the one stop control ---
settings = prod["views"][5]
sec = settings["sections"]
check("Settings (K1 fix round): the status strip is the first block of the view, then the heading across the page, the guarded time-slot editor with its defaults note in TWO columns and TWO grid rows, then the Gentle settings as two one column cards (what is in use now; the controls), in a view of three columns at most, in this document order (the phone order); the editor is the 1 + 2 wide block of before and no section spans the whole page but the heading",
      [s["column_span"] for s in sec] == [3, 3, B.SETTINGS_EDITOR_SPAN, B.SETTINGS_GENTLE_SPAN, B.SETTINGS_GENTLE_SPAN] == [3, 3, 2, 1, 1] and sec[0]["cards"][0]["type"] == "custom:ecco-status-strip-card" and len(sec[0]["cards"]) == 1
      and [[c["type"] for c in s["cards"]] for s in sec] == [["custom:ecco-status-strip-card"], ["heading"], ["custom:ecco-tou-settings-card", "markdown"], ["custom:ecco-charging-card"], ["custom:ecco-charging-card"]]
      and [s.get("row_span", 1) for s in sec] == [1, 1, B.SETTINGS_EDITOR_ROW_SPAN, 1, 1] and B.SETTINGS_EDITOR_ROW_SPAN == 2
      and [c.get("view") for s in sec[3:] for c in s["cards"]] == ["settings", "settings"] and [c.get("settings_part") for s in sec[3:] for c in s["cards"]] == ["now", "controls"]
      and settings["max_columns"] == B.SETTINGS_PAGE_COLUMNS == 3 and settings.get("dense_section_placement") is True and B.SETTINGS_GENTLE_SPAN + B.SETTINGS_EDITOR_SPAN == settings["max_columns"])
gentle_shell = next(c for s in prod["views"][1]["sections"] for c in s["cards"] if c.get("type") == "custom:ecco-scene-shell")
other_shells = [c for v in prod["views"][2:5] for s in v["sections"] for c in s["cards"] if c.get("type") == "custom:ecco-scene-shell"]
check("K1 (F2): the Gentle page uses the shell's BAND layout (scene on top at its own crop height, the Gentle dock under it at the page width), so the scene can no longer be stretched to the height of a narrow dock column (a 1620 px high zoomed garden measured in a real Home Assistant at 1440 px); the other pages name no layout and keep their defaults",
      gentle_shell.get("layout") == B.GENTLE_LAYOUT == "band" and len(other_shells) == 3 and all("layout" not in c for c in other_shells))
check("K1 (F3): the slot defaults note takes the whole row of its section (it was a half width card with the other half of its row empty); the two Gentle settings cards are the SAME view in two parts and the part names are the only difference between them",
      next(c for c in sec[2]["cards"] if c["type"] == "markdown").get("grid_options") == {"columns": "full"}
      and {k: v for k, v in sec[3]["cards"][0].items() if k != "settings_part"} == {k: v for k, v in sec[4]["cards"][0].items() if k != "settings_part"}
      and sec[3]["cards"][0]["settings_part"] == "now" and sec[4]["cards"][0]["settings_part"] == "controls")
settings_md = next(c for c in sec[2]["cards"] if c["type"] == "markdown")
check("L1 (L1-6, L1-5): the defaults note is titled in plain words (Slot defaults; the production copy rule bans the three letter schedule word), its wording is unchanged, and no stale arrangement wording is left in the generated file or the builder (left column, wide column, ONE column on the LEFT, the three-section split waiting for a proof)",
      settings_md.get("title") == "Slot defaults" and "TOU defaults" not in prod_text and "any value from 0 to 100 %" in " ".join(settings_md["content"].split())
      and not re.search(r"GENTLE SETTINGS \(left column\)|TIME SLOTS \(wide column|ONE column on the LEFT|SETTINGS_LEFT_SPAN|SETTINGS_RIGHT_SPAN", prod_text + Path(B.__file__).read_text(encoding="utf-8"))
      and "three-section split" not in Path(B.__file__).read_text(encoding="utf-8"))
check("Settings: exactly ONE holder of STOP GRID CHARGING exists in the view (the strip's), the TOU card and the Gentle settings hold none, and no second strip",
      f4_holders(settings) in ([("custom:ecco-status-strip-card", "entities")], [("custom:ecco-scene-shell", "strip_entities"), ("custom:ecco-status-strip-card", "entities")])
      and sum(1 for s in sec for c in s["cards"] if c["type"] == "custom:ecco-status-strip-card") == 1 and settings["sections"][0]["cards"][0].get("f4_always") is True
      and not re.search(r"stop_grid_charging|f4_button|f4_always", json.dumps([c for s in sec[1:] for c in s["cards"]])))
check("Settings: nothing was removed from the page: the six slots stay configurable (the TOU card is the legacy card plus phone_fold only, so all slots and pens are as before), the settings card is the same card with the same view, and the defaults note is still there with the 0 to 100 % wording",
      {k: v for k, v in sec[2]["cards"][0].items() if k != "phone_fold"} == tou_legacy and sec[2]["cards"][0]["phone_fold"] is True
      and "any value from 0 to 100 %" in " ".join(sec[2]["cards"][1]["content"].split()) and not re.search(r"(?m)^\s*#.*PV STRINGS", prod_text))
# --- (h) the System Health Clock row (one source with the Real House card: sensor.ecco_health_rtc) ---
hbody = sh_top[2]["custom_fields"]["health"].strip()
check("System Health: the tile gains ONE row, Clock, read from sensor.ecco_health_rtc beside the RTC Stall row (never replacing it) and every legacy row is still there",
      hbody.count("['Clock', clockRow[0], clockRow[1]]") == 1 and hbody.count("sensor.ecco_health_rtc") == 1 and "['RTC Stall', stall ? 'Detected' : 'Clear', !stall]" in hbody
      and all(r in hbody for r in ("'Telemetry'", "'Configuration'", "'NTP Sync'", "'Clock Error'", "'Read Failures'")), hbody[:100])
if NODE:
    assert hbody.startswith("[[[") and hbody.endswith("]]]")
    def rtc(state, codes=None, as_text=False):
        if state is None:
            return {}
        a = {} if codes is None else {"reason_codes": (str(codes) if as_text else codes)}
        return {"sensor.ecco_health_rtc": {"state": state, "attributes": a}}
    h_cases = [rtc("HEALTHY", []), rtc("WARNING", ["RTC_CORRECTION_ACTIVE"]), rtc("WARNING", ["RTC_CORRECTION_ACTIVE"], as_text=True), rtc("WARNING", ["RTC_CORRECTION_ACTIVE", "RTC_NTP_UNSYNCED"]),
               rtc("WARNING", ["RTC_STALL_DETECTED"]), rtc("WARNING", None), rtc("FAILED", ["RTC_CORRECTION_STUCK"]), rtc("DEGRADED", []), rtc("UNKNOWN", []), rtc("unavailable"), rtc(None),
               rtc("WARNING", ["RTC_CORRECTION_STUCK"])]
    ph = subprocess.run([NODE, "--input-type=module", "-e", JS_STATES], input=json.dumps({"body": hbody[3:-3], "cases": h_cases}).encode("utf-8"), capture_output=True, timeout=60)
    check("System Health: the tile's script runs under node for every Clock case without an error", ph.returncode == 0 and "ERROR" not in ph.stdout.decode("utf-8"), ph.stderr.decode("utf-8", "replace")[:300] + ph.stdout.decode("utf-8", "replace")[:200])
    hout = json.loads(ph.stdout.decode("utf-8")) if ph.returncode == 0 else [""] * len(h_cases)
    ROW = re.compile(r"background:(#[0-9a-f]{6});[^>]*></span>\s*<span[^>]*>([^<]*)</span>\s*<span[^>]*>([^<]*)</span>")
    def clock_row(html):
        rows = {m.group(2): (m.group(3), m.group(1)) for m in ROW.finditer(html)}
        return rows.get("Clock"), rows.get("RTC Stall")
    GRN, RED_ = "#39d27a", "#ff6376"
    got = [clock_row(o)[0] for o in hout]
    check("System Health: Clock reads Healthy (green) for HEALTHY, Correcting (green) for a WARNING whose ONLY reason is RTC_CORRECTION_ACTIVE (a list or a text), and the sensor's own word in red otherwise: Warning for any other or extra reason or no reason, Failed, Degraded; a stuck correction is never softened",
          got[0] == ("Healthy", GRN) and got[1] == ("Correcting", GRN) and got[2] == ("Correcting", GRN) and got[3] == ("Warning", RED_) and got[4] == ("Warning", RED_) and got[5] == ("Warning", RED_)
          and got[6] == ("Failed", RED_) and got[7] == ("Degraded", RED_) and got[11] == ("Warning", RED_), str(got))
    check("System Health: an unknown, unavailable or missing sensor reads Unknown (never Healthy, never Correcting), and the RTC Stall row is drawn in every case",
          got[8] == ("Unknown", RED_) and got[9] == ("Unknown", RED_) and got[10] == ("Unknown", RED_) and all(clock_row(o)[1] is not None for o in hout), str(got))
# --- (i) every generated card configuration passes the card's OWN validator (run under node over the TypeScript sources and the strip's JavaScript) ---
if NODE:
    JS_VALID = ("const F = process.argv.slice(1); const strip = await import(F[0]); const shell = await import(F[1]); const chg = await import(F[2]); const exp = await import(F[3]); const strat = await import(F[4]); "
                "let s=''; for await (const c of process.stdin) s+=c; const j=JSON.parse(s); const t = (fn) => { try { const r = fn(); return r && r.ok === false ? r.errors : (r && r.ok === true ? [] : []); } catch (e) { return [String(e.message || e)]; } }; "
                "console.log(JSON.stringify({strip: j.strip.map(c => t(() => strip.validateConfig(c))), shell: j.shell.map(c => t(() => shell.parseConfig(c))), chg: j.chg.map(c => t(() => chg.validateConfig(c))), "
                "exp: j.exp.map(c => t(() => exp.normaliseConfig(c))), strat: j.strat.map(c => t(() => strat.normaliseConfig(c))), "
                "nstrip: j.nstrip.map(c => t(() => strip.validateConfig(c))), nshell: j.nshell.map(c => t(() => shell.parseConfig(c))), nchg: j.nchg.map(c => t(() => chg.validateConfig(c))), "
                "nexp: j.nexp.map(c => t(() => exp.normaliseConfig(c)))}))")
    docks_all = [d for c in shells for d in c["docks"]]
    pv = subprocess.run([NODE, "--input-type=module", "-e", JS_VALID, (REPO / "frontend/ecco-status-strip-card/ecco-status-strip-card.js").as_uri(), (REPO / "frontend/ecco-scene-shell/src/config.ts").as_uri(),
                         (REPO / "frontend/ecco-charging-card/src/config.ts").as_uri(), (REPO / "frontend/ecco-exporting-card/src/config.ts").as_uri(), (REPO / "frontend/ecco-strategy-card/src/config.ts").as_uri()],
                        input=json.dumps({"strip": strips + geek_strips, "shell": shells, "chg": charging_cards, "exp": exporting_cards, "strat": strategy_cards_all,
                                          # negative controls: a safety chip that may not be hidden, an unknown focus and chrome key, an unknown twin key, a gate id that is not an entity id
                                          "nstrip": [{**strips[0], "hide_chips": ["readiness"]}, {**strips[0], "end_path": "//evil.example/x"}], "nshell": [{**shells[0], "focus": "bogus"}, {**shells[0], "chrome": {"bogus": True}}],
                                          "nchg": [{**charging_cards[0], "gentle": {"bogus": "sensor.x"}}], "nexp": [{**exporting_cards[0], "sources": {**exporting_cards[0]["sources"], "manual_write": "not an id"}}]}).encode("utf-8"), capture_output=True, timeout=120)
    check("the card validators run under node over every generated strip, shell, Charging, Exporting and Strategy configuration without an error", pv.returncode == 0, pv.stderr.decode("utf-8", "replace")[:400])
    vr = json.loads(pv.stdout.decode("utf-8")) if pv.returncode == 0 else {}
    check("every generated configuration is accepted by its own card's validator: the eleven strips (hide_chips included), the four shells (focus and chrome included), the five Charging cards (the gentle twins and the five gates included), the Exporting card (device and gates) and the five Strategy cards (Morning and Tonight included)",
          vr and all(not e for k in ("strip", "shell", "chg", "exp", "strat") for e in vr[k]) and [len(vr[k]) for k in ("strip", "shell", "chg", "exp", "strat")] == [11, 4, 5, 1, 5], str({k: [e for e in v if e] for k, v in vr.items()}))
    check("the validators are not vacuous: a hidden safety chip, a web address as the End link, an unknown focus, an unknown chrome key, an unknown twin key and a gate that is not an entity id are each refused",
          vr and all(len(e) > 0 for k in ("nstrip", "nshell", "nchg", "nexp") for e in vr[k]) and [len(vr[k]) for k in ("nstrip", "nshell", "nchg", "nexp")] == [2, 2, 1, 1], str({k: vr[k] for k in vr if k.startswith("n")}))

# ------------------------------------------------------------------------------------------------------------------------------
print("[13] 26 Dec 2026 (ramp25, integrate stage): the Morning report and the Tonight list on the Gentle page, and the strip's end-time sensors and End link")
SC = "custom:ecco-strategy-card"
gentle_view = prod["views"][1]
gsec = gentle_view["sections"]
check("Gentle page: the strip, then the Morning report and the Tonight list as two standalone flat strategy cards of two columns each (side by side from four columns), then the scene shell; the page is still four columns wide; neither card carries a link",
      [[c["type"] for c in s["cards"]] for s in gsec] == [["custom:ecco-status-strip-card"], [SC], [SC], ["custom:ecco-scene-shell"]]
      and [c["view"] for s in gsec[1:3] for c in s["cards"]] == ["morning", "tonight"] and [s["column_span"] for s in gsec] == [4, B.GENTLE_TOP_SPAN, B.GENTLE_TOP_SPAN, 4] == [4, 2, 2, 4]
      and gentle_view["max_columns"] == 4 and all(c.get("surface") == "flat" and c["plan"] == {"entity_prefix": "ecco_clock_dongle"} and "link" not in c for s in gsec[1:3] for c in s["cards"])
      and [i for i, s in enumerate(gsec) if s["cards"][0].get("type") == "custom:ecco-scene-shell"] == [3], str([[c["type"] for c in s["cards"]] for s in gsec]))
shared_strategy = strategy_cards_all[0]["entities"]
check("strategy: exactly five strategy cards in the file (the Tomorrow dock of the main page, Morning and Tonight on the Gentle page, the Today and Tomorrow docks of the Intelligence page), all sharing the one mapping; Solar trust and Road to everyday use are on NO dashboard (their wiring needs the coordinator's confirmed road text and a placement decision)",
      sorted(c["view"] for c in strategy_cards_all) == sorted(["tomorrow-dock", "morning", "tonight", "today", "tomorrow"]) and len(strategy_cards_all) == 5 and all(c["entities"] == shared_strategy for c in strategy_cards_all)
      and not re.search(r"(?m)^\s+view: (?:solar|road)\s*$", prod_text + geek_text) and not re.search(r"(?m)^\s+road:\s*$", prod_text + geek_text) and "solar_accuracy" not in prod_text and "solar_dampening" not in prod_text,
      str(sorted(c["view"] for c in strategy_cards_all)))
NIGHTLY_KEYS = {"nightly_next_start": "sensor.ecco_nightly_next_start", "nightly_last_result": "input_text.ecco_nightly_last_result", "nightly_last_attempt": "input_text.ecco_nightly_last_attempt"}
strategy_entity_keys = ts_list("ecco-strategy-card/src/config.ts", "ENTITY_KEYS")
check("strategy: the shared mapping carries nightly_next_start, nightly_last_result and nightly_last_attempt with exactly these ids, each a key the Strategy card knows (read from its source), once in the generated text",
      {k: shared_strategy.get(k) for k in NIGHTLY_KEYS} == NIGHTLY_KEYS and set(NIGHTLY_KEYS) <= set(strategy_entity_keys) and all(f"{k}: {v}" in prod_text and prod_text.count(f"{k}: {v}") == 1 for k, v in NIGHTLY_KEYS.items()), str(strategy_entity_keys))
check("strategy: the two helpers and the next-start sensor are defined by the repository's own nightly package (nothing else is let through the contract check for them)",
      nightly_helpers_defined and "sensor.ecco_nightly_next_start".split(".", 1)[1] in package_uids)
# the Morning report is wired only because the nightly package writes its pending text BEFORE it records the attempt, in the very next action (a restart between them then leaves ASKED, never the text of an earlier night),
# and it writes the night outcomes the card reads. The card's own test (frontend/ecco-strategy-card/test/panels.test.ts) reads the same package and fails on a first word of a result text that the card does not know.
asked_write = re.search(r'entity_id: input_text\.ecco_nightly_last_result\s+data:\s+value: "\{\{ \(\'ASKED \'', NIGHTLY_PKG_TEXT)
attempt_write = re.search(r'entity_id: input_text\.ecco_nightly_last_attempt\s+data:\s+value: "\{\{ window_start \| string \}\}"', NIGHTLY_PKG_TEXT[asked_write.end():]) if asked_write else None
check("Morning report precondition: the nightly start writes the ASKED text into the result helper and then, in the very next action, records the attempt (one action between the ASKED write and the end of the attempt write)",
      bool(asked_write and attempt_write) and NIGHTLY_PKG_TEXT[asked_write.end():][:attempt_write.start()].count("- action:") == 1, str((bool(asked_write), bool(attempt_write))))
check("Morning report precondition: the package also writes REQUESTING and WAITING (the other two pending texts) and the night outcomes FINISHED and ENDED, which the card reads in their own words",
      all(w in NIGHTLY_PKG_TEXT for w in ("('REQUESTING ' ~", "('WAITING ' ~", "FINISHED ", "ENDED ")))
check("Morning and Tonight make no service call: the generated cards name no script, button, switch, action or service (the Strategy card has no call API; its build test also refuses a callService in the bundle)",
      not re.search(r"callService|call_service|\"service\"|\"action\"|tap_action|hold_action|script\.|button\.", json.dumps(gsec[1:3])))
# --- the status strip: the end-time sensors and the End link ---
fp_ends = fp_card["free_power"]["ends_at"]
dump_ends = exporting_cards[0]["dump_to_grid"]["ends_at"]
check("status strip: every strip (seven Production, four Geek) names free_power_ends_at and dump_ends_at, the very sensors the Charging master card and the Exporting card read as ends_at (one source for the time left on every card)",
      all(s["entities"].get("free_power_ends_at") == fp_ends == "sensor.ecco_clock_dongle_free_power_ends_at" and s["entities"].get("dump_ends_at") == dump_ends == "sensor.ecco_clock_dongle_dump_to_grid_ends_at" for s in strips + geek_strips) and len(strips + geek_strips) == 11)
END_PATH = "/ecco-production/ecco-charge-export"
check("status strip: every strip carries end_path, the page that holds End and restore: the Charge and export view of this file (path ecco-charge-export, under the registered dashboard path ecco-production); it is a navigation link only (no service call, the STOP GRID CHARGING region is unchanged)",
      all(s.get("end_path") == END_PATH for s in strips + geek_strips) and B.DASH_URL == "ecco-production" and prod["views"][2]["path"] == "ecco-charge-export" and len(re.findall(r"(?m)^\s+end_path: ", prod_text)) == 7 and len(re.findall(r"(?m)^\s+end_path: ", geek_text)) == 4
      and END_PATH == f"/{B.DASH_URL}/{prod['views'][2]['path']}")
check("status strip: the one shared strip mapping has no other change: it still names the display twins and the one F4 button, and has exactly the keys the strip card understands",
      set(strips[0]["entities"]) == set(strip_keys) and strips[0]["entities"]["f4_button"] == "button.ecco_clock_dongle_stop_grid_charging" and len(B.STRIP_ENTITIES) == len(strip_keys))

print("")
if FAILURES:
    print(f"{len(FAILURES)} check(s) FAILED:")
    for n in FAILURES:
        print(f"  - {n}")
    sys.exit(1)
print("All WP7 product dashboard checks passed.")
print("These prove the generated text and its relation to the legacy dashboard and the contract; they do not run Home Assistant or a browser.")
