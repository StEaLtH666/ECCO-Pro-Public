#!/usr/bin/env python3
"""Geek Mode coverage suite (ECCO Intelligence tab): every available source and attribute of the view is in the catalogue (the
universe is COMPUTED from code, never typed), and every way of getting that wrong is caught (mutation tests).

  [1] the contract: every ENTITY_IDS entity, every attribute list entry, every block key, every decision label, derived here from
      advisory_contract directly (not through the tool), is in the committed catalogue
  [2] the REAL engine: one SHADOW cycle on the shared synthetic inputs publishes entity payloads; every attribute and every
      first-level key of every dict attribute it publishes is in the catalogue (the tool's reading of the advisors' source is checked
      against what the engine really emits)
  [3] packages, dashboard, card and live shape: the pause helper, the watchdog, the three alert automations and the reserve helper;
      every entity the dashboard references; every attribute the Production card reads; nothing live is undeclared
  [4] reproducibility: the tool, run on a scratch copy of the code, writes a catalogue byte-identical to the committed one
  [5] MUTATIONS (each must fail with the right message): a source dropped; an attribute dropped; an invented attribute; an undeclared
      attribute added to a scratch copy of the contract (constant and payload; constant only); an undeclared advice key; a new
      automation; a new entity; a changed description; an orphan text; a missing text; an unalerted status
  [5c] D-8 (26 Dec 2026): the diagnostics download is read from the new structure (`_base_diagnostics` holds the literal, `diagnostics` adds the sections that exist only with a switch on); every key is still
       counted (a key added to either place is UNCATALOGUED), a shape the tool cannot read is refused, and the one section without a text yet is declared, named in the output and checked
  [5b] a diagnostics section that another change adds (the Ghost update's advice_incidents) has its text in DIAG_SECTIONS_ARRIVING: unused
      on a tree without the section, used on one with it, never a way to hide a missing text, and the regeneration a merge needs

Test-only, no network, nothing live. Scratch copies live in the system temp directory and are removed.
"""

from __future__ import annotations

import ast
import copy
import dataclasses
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _geek_scratch import ROOT, cleanup, copy_outputs, copy_read_set, patch_file, run_tool, scratch_dir  # noqa: E402

FAILURES: list[str] = []


def check(name: str, condition: bool, detail: str = "") -> None:
    if condition:
        print(f"  PASS  {name}")
    else:
        FAILURES.append(name)
        print(f"  FAIL  {name}" + (f" - {detail}" if detail else ""))


sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "intelligence" / "tests"))
import geek_mode_coverage as G  # noqa: E402
import geek_mode_texts_intelligence as T  # noqa: E402
from intelligence import advisory_contract as ac  # noqa: E402
from intelligence import site_decisions as sd  # noqa: E402

cat = json.loads((ROOT / G.CATALOGUE_REL).read_bytes())
by_eid = {s["entity_id"]: s for s in cat["sources"]}


def names(eid: str) -> set[str]:
    return {a["name"] for a in by_eid[eid]["attributes"]}


# ===========================================================================
print("[1] the contract, derived here directly")
# ===========================================================================
check("all 13 contract entities are catalogued sources", len(ac.ENTITY_IDS) == 13 and all(e in by_eid for e in ac.ENTITY_IDS.values()),
      str([e for e in ac.ENTITY_IDS.values() if e not in by_eid]))
expect = {ac.ENTITY_IDS["status"]: set(ac.STATUS_RECORDED + ac.STATUS_UNRECORDED), ac.ENTITY_IDS["accuracy"]: set(ac.DIAG_RECORDED),
          ac.ENTITY_IDS["data_quality"]: set(ac.DIAG_RECORDED), ac.ENTITY_IDS["fresh"]: set(ac.FRESH_RECORDED)}
expect.update({ac.ENTITY_IDS[k]: set(ac.ITEM_RECORDED + ac.ITEM_UNRECORDED) for k in ac.ADVICE_ITEMS})
expect.update({ac.ENTITY_IDS[k]: set(ac.FORECAST_RECORDED + ac.FORECAST_UNRECORDED) for k in ac.FORECAST_ITEMS})
for eid, attrs in sorted(expect.items()):
    missing = sorted(attrs - names(eid))
    check(f"{eid}: all {len(attrs)} contract attributes are in the catalogue", not missing, str(missing))
check("the status entity's catalogue attributes are exactly the 27 contract ones plus Home Assistant's three, plus nested paths",
      {n for n in names(ac.ENTITY_IDS["status"]) if "." not in n} == expect[ac.ENTITY_IDS["status"]] | {"friendly_name", "device_class", "options"})
st = names(ac.ENTITY_IDS["status"])
for block, keys in ac.BLOCK_KEYS.items():
    check(f"status.{block}: every declared block key is a catalogue path", all(f"{block}.{k}" in st for k in keys), str(keys))
labels = [sd.display_label(d) for d in sd.DECISION_IDS]
check("status.decisions: all nine I-D labels are catalogue paths", all(f"decisions.{lb}" in st for lb in labels) and len(labels) == 9)
check("status.last_good: generated_at and values", {"last_good.generated_at", "last_good.values"} <= st)
for k in ac.PV_TOMORROW_SUMMARY_KEYS:
    check(f"pv_tomorrow.advice.{k} is a catalogue path", f"advice.{k}" in names(ac.ENTITY_IDS["pv_tomorrow"]))
for k, v in ac.ITEM_UNITS.items():
    check(f"{k}: the catalogue source unit is the contract's {v!r}", by_eid[ac.ENTITY_IDS[k]]["unit"] == v)
check("the non-OK advice shape (status, blocker_codes) is a catalogue path of all seven items and forecasts",
      all({"advice.status", "advice.blocker_codes"} <= names(ac.ENTITY_IDS[k]) for k in ac.ADVICE_ITEMS + ac.FORECAST_ITEMS))
check("engine_comparison keys are catalogue paths of the charge target", len([n for n in names(ac.ENTITY_IDS["charge_target"]) if n.startswith("engine_comparison.")]) == 6)
check("the contract field that no entity publishes (scorecard_report) is an exception, not silently missing",
      any(e["id"] == "envelope.scorecard_report" and e["reason"] == "not_exposed_in_states" for e in cat["exceptions"]))
check("the coverage function finds no problem with the committed catalogue", G.coverage_problems(cat, G.build_universe()) == [])

# ===========================================================================
print("")
print("[2] the real engine: what one SHADOW cycle publishes is covered")
# ===========================================================================
import _cycle_fixtures as CF  # noqa: E402
from intelligence.shadow_cycle import run_cycle  # noqa: E402

DYNAMIC = {"self_test"}      # a dict whose keys are check codes: the keys are data, not attribute names
real_missing: list[str] = []
ok_items: list[str] = []
for label, inputs in (("synthetic decisions recorded", CF.cycle_inputs(synthetic_recorded=True)), ("all decisions open", CF.cycle_inputs()),
                      ("paused", CF.cycle_inputs(paused=True)), ("stale liveness", CF.cycle_inputs(synthetic_recorded=True, stale_liveness=True))):
    env = run_cycle(inputs)
    for eid, (state, rec, unrec) in ac.to_entity_payloads(env).items():
        have = names(eid)
        for k, v in {**rec, **unrec}.items():
            if k not in have:
                real_missing.append(f"{label}: {eid} {k}")
            if isinstance(v, dict) and k not in DYNAMIC:
                real_missing += [f"{label}: {eid} {k}.{kk}" for kk in v if f"{k}.{kk}" not in have]
        if rec.get("status") == "OK" and rec.get("kind") in ac.ITEM_UNITS and label == "synthetic decisions recorded":
            ok_items.append(rec["kind"])
check("every attribute and first-level key the real cycle publishes is in the catalogue (4 situations)", not real_missing, str(real_missing[:6]))
check("the real cycle with recorded synthetic decisions produces OK advice (so real advice shapes were compared)", len(ok_items) >= 1,
      f"OK items: {ok_items}")
print(f"  info  real cycle: OK items with the synthetic decisions recorded: {sorted(ok_items)}")

# ===========================================================================
print("")
print("[3] packages, dashboard, card, live shape")
# ===========================================================================
pkg = G._yaml(ROOT, "home-assistant/packages/ecco_intelligence.yaml")
check("the pause helper is catalogued", "input_boolean.ecco_intel_paused" in by_eid and ac.ENTITY_IDS["paused"] in by_eid)
check("the watchdog is catalogued", "binary_sensor.ecco_intel_watchdog_fresh" in by_eid)
alerts = {f"automation.{G._slug(a['alias'])}": a["id"] for a in pkg["automation"]}
check("all three alert automations are catalogued, by the entity id Home Assistant derives from the alias", len(alerts) == 3 and all(e in by_eid for e in alerts), str(alerts))
check("their source ids carry the automation's own unique id", all(by_eid[e]["id"] == f"intel.automation.{i[len('ecco_intel_'):]}" for e, i in alerts.items()))
check("the raise-only reserve helper (the prefs package) is catalogued", "input_number.ecco_advisory_reserve_raise_pct" in by_eid)
dash = G._yaml(ROOT, "home-assistant/dashboards/ecco_intelligence.yaml")
dash_ents = G._dashboard_entities(ROOT)
check("the dashboard references 13 entities, all catalogued", len(dash_ents) == 13 and all(e in by_eid for e in dash_ents), str(dash_ents))
card = G._card_reads(ROOT)
check("the card's default entities are the contract's 13", sorted(card["entities"]) == sorted(ac.ENTITY_IDS.values()))
all_names = {n.split(".")[0] for s in cat["sources"] for n in (a["name"] for a in s["attributes"])}
check("every attribute name the Production card reads is a catalogue attribute (Geek Mode shows at least all of Production)",
      set(card["attributes"]) <= all_names, str(sorted(set(card["attributes"]) - all_names)))
check("every block key the card reads is a catalogue path of the status entity",
      all(f"{b}.{k}" in st for b, ks in card["blocks"].items() if b in ac.BLOCK_KEYS or b == "last_good" for k in ks))
check("the card's one advice key (binding_constraint) is a catalogue path", "advice.binding_constraint" in names(ac.ENTITY_IDS["charge_target"]))
shape = G.load_shape(ROOT / G.SHAPE_REL)
live = G.compare_live(G.build_universe(), shape)
check("the live shape lists 16 entities, every one declared (nothing UNDECLARED)", live["live_entities"] == 16 and live["undeclared"] == [], str(live["undeclared"][:3]))
check("no declared entity is missing live; the one not checked is the reserve helper (outside the listing's name filter)",
      not [r for r in live["not_present_live"] if r["path"] is None] and live["not_checked_live"] == ["input_number.ecco_advisory_reserve_raise_pct"])
check("every declared-but-absent live attribute is explained as conditional",
      all(r["why"].startswith("conditional") for r in live["not_present_live"]), str([r for r in live["not_present_live"] if not r["why"].startswith("conditional")][:2]))
live_attr_count = sum(1 for (e, p), v in live["attributes"].items() if v["live"] == "PRESENT_LIVE")
check("the live listing's 335 attribute rows are all matched or explained", live_attr_count + len(live["not_present_live"]) >= 335, str(live_attr_count))

# ===========================================================================
print("")
print("[4] reproducibility: the catalogue is a pure function of the code")
# ===========================================================================
S1, O1 = scratch_dir(), scratch_dir()
try:
    copy_read_set(S1)
    rc, out = run_tool("geek_mode_coverage.py", "--repo-root", str(S1), "--out-root", str(O1), "--no-shape")
    check("the tool runs on a scratch copy of the code", rc == 0, out[-300:])
    p = O1 / G.CATALOGUE_REL
    check("the catalogue it writes is byte-identical to the committed one", p.is_file() and p.read_bytes() == (ROOT / G.CATALOGUE_REL).read_bytes())

    # ===========================================================================
    print("")
    print("[5] mutations: each must fail, with the right message")
    # ===========================================================================
    def mutate_scratch(label, edits, expect, *, expect_rc=1):
        d, o = scratch_dir(), scratch_dir()
        try:
            copy_read_set(d)
            for rel, old, new in edits:
                if old == "APPEND":
                    f = d / rel
                    f.write_text(f.read_text(encoding="utf-8") + new, encoding="utf-8", newline="\n")
                else:
                    patch_file(d / rel, old, new)
            rc, out = run_tool("geek_mode_coverage.py", "--repo-root", str(d), "--out-root", str(o), "--no-shape")
            check(f"mutation '{label}' is refused (exit {expect_rc})", rc == expect_rc, f"rc={rc}: {out[-300:]}")
            check(f"mutation '{label}': the message says {expect!r}", expect in out, out[-400:])
        finally:
            cleanup(d, o)

    CONTRACT = "intelligence/advisory_contract.py"
    mutate_scratch("an undeclared attribute added to the contract (list and payload)",
                   [(CONTRACT, 'STATUS_RECORDED = ("mode",', 'STATUS_RECORDED = ("zz_new_attr", "mode",'),
                    (CONTRACT, '"drift": None, "calibration": None, "kind": "status", "status": env.status,',
                     '"drift": None, "calibration": None, "kind": "status", "status": env.status, "zz_new_attr": 1,')],
                   "UNCATALOGUED attribute sensor.ecco_intel_status zz_new_attr")
    mutate_scratch("an attribute added to the contract's list only (nothing publishes it)",
                   [(CONTRACT, 'STATUS_RECORDED = ("mode",', 'STATUS_RECORDED = ("zz_listed_only", "mode",')],
                   "the contract attribute list and the payload the contract builder produces disagree")
    mutate_scratch("an attribute published without being listed",
                   [(CONTRACT, '"drift": None, "calibration": None, "kind": "status", "status": env.status,',
                     '"drift": None, "calibration": None, "kind": "status", "status": env.status, "zz_unlisted": 1,')],
                   "zz_unlisted")
    mutate_scratch("an undeclared advice key in the charge-target advisor",
                   [("intelligence/charge_target.py", 'rec = {"target_soc_pct": target, "raw_target_soc_pct": round(raw, 2), "binding_constraint": binding,',
                     'rec = {"zz_new_advice_key": 1, "target_soc_pct": target, "raw_target_soc_pct": round(raw, 2), "binding_constraint": binding,')],
                   "UNCATALOGUED attribute sensor.ecco_intel_charge_target advice.zz_new_advice_key")
    mutate_scratch("an undeclared key in the pv_tomorrow summary key set",
                   [(CONTRACT, 'PV_TOMORROW_SUMMARY_KEYS = frozenset({"inflation",', 'PV_TOMORROW_SUMMARY_KEYS = frozenset({"zz_pv_key", "inflation",')],
                   "UNCATALOGUED attribute sensor.ecco_intel_pv_tomorrow advice.zz_pv_key")
    mutate_scratch("a new block key",
                   [(CONTRACT, '"accuracy": frozenset({"mae_7d", "coverage_7d", "n"}),', '"accuracy": frozenset({"mae_7d", "coverage_7d", "n", "zz_block"}),')],
                   "UNCATALOGUED attribute sensor.ecco_intel_status accuracy.zz_block")
    mutate_scratch("a new alert automation in the presentation package",
                   [("home-assistant/packages/ecco_intelligence.yaml", "APPEND",
                     '\n  - id: "ecco_intel_alert_zz_new"\n    alias: "ECCO Intel - alert: zz new"\n    triggers:\n      - trigger: homeassistant\n'
                     '        event: start\n    actions: []\n')],
                   "UNCATALOGUED source intel.automation.alert_zz_new")
    # review round 4 (reviewer mutants P3 and P5): an entity of a kind the tool does not model used to be skipped, and the ledger still said 'match a regeneration'
    PKG = "home-assistant/packages/ecco_intelligence.yaml"
    mutate_scratch("[r4 P3] an input_number added to the presentation package (a domain the tool does not model)",
                   [(PKG, "APPEND", '\ninput_number:\n  ecco_intel_zz_probe:\n    name: "ECCO Intel zz probe"\n    min: 0\n    max: 1\n')],
                   "the top-level key(s) ['input_number'] define entities")
    mutate_scratch("[r4 P5] a template sensor added to the presentation package (a template kind the tool does not model)",
                   [(PKG, "\nautomation:\n", '\n  - sensor:\n      - name: "ECCO Intel zz probe"\n        unique_id: "ecco_intel_zz_probe"\n        state: "1"\n\nautomation:\n')],
                   "the template block key(s) ['sensor'] define entities")
    mutate_scratch("a new contract entity",
                   [(CONTRACT, '"watchdog_fresh": "binary_sensor.ecco_intel_watchdog_fresh",', '"watchdog_fresh": "binary_sensor.ecco_intel_watchdog_fresh",\n    "zz_extra": "sensor.ecco_intel_zz_extra",')],
                   "ENTITY_IDS holds ['zz_extra'] that this tool does not classify")
    mutate_scratch("a new diagnostics section",
                   [("custom_components/ecco_intelligence/coordinator.py", '"mode": MODE, "versions": {"integration_version"', '"zz_new_section": 1, "mode": MODE, "versions": {"integration_version"')],
                   "UNCATALOGUED diagnostics section zz_new_section")
    COORD = "custom_components/ecco_intelligence/coordinator.py"
    mutate_scratch("[D-8] a new diagnostics section added by `diagnostics` itself, next to the switch-gated one (the wrapper's keys are counted too)",
                   [(COORD, '            out["solar_coordination"] = self.coord.diagnostics()\n', '            out["solar_coordination"] = self.coord.diagnostics()\n            out["zz_wrapper_section"] = 1\n')],
                   "UNCATALOGUED diagnostics section zz_wrapper_section")
    mutate_scratch("[D-8] a new diagnostics section added by `diagnostics` outside the switch (it is a section all the same)",
                   [(COORD, '        return out\n\n    def _base_diagnostics', '        out["zz_always_section"] = 1\n        return out\n\n    def _base_diagnostics')],
                   "UNCATALOGUED diagnostics section zz_always_section")
    mutate_scratch("[D-8] `diagnostics` changes the download in a way the tool cannot read (an update): refused, never skipped",
                   [(COORD, '        return out\n\n    def _base_diagnostics', '        out.update({"zz_updated": 1})\n        return out\n\n    def _base_diagnostics')],
                   "has a shape that tools/geek_mode_coverage.py cannot read")
    mutate_scratch("[D-8] a section key that is not a literal: refused",
                   [(COORD, '            out["solar_coordination"] = self.coord.diagnostics()\n', '            out[self.coord.name] = self.coord.diagnostics()\n')],
                   "has a shape that tools/geek_mode_coverage.py cannot read")
    mutate_scratch("a new contract envelope field that no entity publishes",
                   [(CONTRACT, "    scorecard_report: Mapping | None = None      # NOT published; never contains 'recommended'",
                     "    scorecard_report: Mapping | None = None      # NOT published; never contains 'recommended'\n    zz_hidden: Mapping | None = None")],
                   "zz_hidden")
    mutate_scratch("a watchdog threshold that no longer follows the integration's constants",
                   [("home-assistant/packages/ecco_intelligence.yaml", "(t - gt) <= 1200", "(t - gt) <= 1500")],
                   "1200 s maximum age derived from the integration constants")

    # ---- mutations of the catalogue itself, found by the coverage function and by --check ----
    cu = G.build_universe()

    def drop_source(c):
        c["sources"] = [s for s in c["sources"] if s["entity_id"] != "sensor.ecco_intel_pv_tomorrow"]

    def drop_attr(c):
        s = next(s for s in c["sources"] if s["entity_id"] == "sensor.ecco_intel_status")
        s["attributes"] = [a for a in s["attributes"] if a["name"] != "pause_control"]

    def invent_attr(c):
        s = next(s for s in c["sources"] if s["entity_id"] == "sensor.ecco_intel_status")
        s["attributes"].append({"name": "invented_value", "description": "x", "unit": None, "priority": "normal"})

    def drop_nested(c):
        s = next(s for s in c["sources"] if s["entity_id"] == "sensor.ecco_intel_charge_target")
        s["attributes"] = [a for a in s["attributes"] if a["name"] != "advice.target_soc_pct"]

    def wrong_id(c):
        next(s for s in c["sources"] if s["entity_id"] == "binary_sensor.ecco_intel_fresh")["id"] = "intel.other"

    def alert_on_uncatalogued(c):
        # review round 2 (reviewer mutant PY2-06): an alert that names an entity no source describes is a hole in the inventory: the strip would read an
        # entity that Geek Mode cannot show. validate_catalogue says it too; this is the coverage function's own line, and it must not be silently dropped
        c["alerts"].append({"id": "zz_alert", "severity": "warning", "entity_id": "sensor.ecco_intel_zz_uncatalogued", "when": {"state_in": ["on"]},
                            "text": "x", "action": "y"})

    for label, fn, expect in (("a source dropped", drop_source, "UNCOVERED source sensor.ecco_intel_pv_tomorrow"),
                              ("an attribute dropped", drop_attr, "UNCOVERED attribute sensor.ecco_intel_status pause_control"),
                              ("a nested attribute dropped", drop_nested, "UNCOVERED attribute sensor.ecco_intel_charge_target advice.target_soc_pct"),
                              ("an invented attribute", invent_attr, "UNAVAILABLE attribute sensor.ecco_intel_status invented_value"),
                              ("a source id changed", wrong_id, "WRONG ID"),
                              ("[r2] an alert on an uncatalogued entity", alert_on_uncatalogued,
                               "alert zz_alert names 'sensor.ecco_intel_zz_uncatalogued', which is not a catalogued source")):
        c = copy.deepcopy(cat)
        fn(c)
        probs = G.coverage_problems(c, cu)
        check(f"coverage_problems finds '{label}'", any(expect in p for p in probs), str(probs[:3]))
        o = scratch_dir()
        try:
            copy_outputs(o)
            (o / G.CATALOGUE_REL).write_bytes(G._json_bytes(c, 4))
            rc, out = run_tool("geek_mode_coverage.py", "--check", "--out-root", str(o))
            check(f"--check fails on '{label}' (the committed catalogue no longer equals a regeneration)", rc == 1 and "intelligence.catalogue.json" in out, out[-300:])
        finally:
            cleanup(o)

    # changing one description
    o = scratch_dir()
    try:
        copy_outputs(o)
        p = o / G.CATALOGUE_REL
        txt = p.read_text(encoding="utf-8")
        old = "The one word that says whether ECCO Intelligence has advice for you right now"
        check("the description to change exists", old in txt)
        p.write_text(txt.replace(old, "A word that says whether there is advice"), encoding="utf-8", newline="\n")
        rc, out = run_tool("geek_mode_coverage.py", "--check", "--out-root", str(o))
        check("--check fails when one description is changed (catalogue and ledger bind to its hash)", rc == 1 and "differs" in out and "intelligence.catalogue.json" in out, out[-300:])
        (o / G.LEDGER_MD_REL).write_text((o / G.LEDGER_MD_REL).read_text(encoding="utf-8") + "extra line\n", encoding="utf-8", newline="\n")
        rc, out = run_tool("geek_mode_coverage.py", "--check", "--out-root", str(o))
        check("--check also fails on a hand-edited ledger", rc == 1 and "GEEK_MODE_COVERAGE_LEDGER_intelligence.md" in out, out[-300:])
        rc, out = run_tool("geek_mode_coverage.py", "--check", "--out-root", str(o / "nowhere"))
        check("--check fails when the generated files are missing", rc == 1 and "missing" in out, out[-300:])
    finally:
        cleanup(o)

    # ---- the texts themselves (in process) ----
    def with_text_mutation(label, apply, undo, expect):
        apply()
        try:
            try:
                G.build_catalogue(cu, T)
                check(f"mutation '{label}' is refused", False, "no error raised")
            except G.CoverageError as exc:
                check(f"mutation '{label}': {expect!r}", expect in str(exc), str(exc)[:300])
        finally:
            undo()

    T.COMMON_ATTRS["zz_orphan"] = T.N("an orphan text")
    with_text_mutation("an orphan common text", lambda: None, lambda: T.COMMON_ATTRS.pop("zz_orphan"), "ORPHAN text (common layer) for attribute zz_orphan")
    saved = T.KIND_ATTRS["item"].pop("advice.reserve")
    with_text_mutation("a missing attribute text", lambda: None, lambda: T.KIND_ATTRS["item"].__setitem__("advice.reserve", saved),
                       "UNCATALOGUED attribute sensor.ecco_intel_charge_target advice.reserve")
    saved = T.SOURCES.pop("intel.fresh")
    with_text_mutation("a missing source text", lambda: None, lambda: T.SOURCES.__setitem__("intel.fresh", saved), "UNCATALOGUED source intel.fresh")
    T.SOURCES["intel.ghost"] = dict(group="health", title="x", priority="normal", description="x")
    with_text_mutation("an orphan source text", lambda: None, lambda: T.SOURCES.pop("intel.ghost"), "ORPHAN text for source intel.ghost")
    saved = T.STATUS_ALERTS.pop("STALE")
    with_text_mutation("a status with no alert text", lambda: None, lambda: T.STATUS_ALERTS.__setitem__("STALE", saved), "the system statuses are")
    saved = T.DIAG_COVERED["mode"]
    T.DIAG_COVERED["mode"] = ("zz_not_a_status_attribute",)
    with_text_mutation("a diagnostics section claimed covered by an attribute that does not exist", lambda: None,
                       lambda: T.DIAG_COVERED.__setitem__("mode", saved), "declared covered by status attributes that do not exist")
    T.DIAG_COVERED["zz_gone"] = ("mode",)
    with_text_mutation("a covered diagnostics section that the download no longer has", lambda: None, lambda: T.DIAG_COVERED.pop("zz_gone"),
                       "ORPHAN text for covered diagnostics section zz_gone")
    saved = T.DIAG_SECTIONS.pop("cadence")
    with_text_mutation("a diagnostics section with no text", lambda: None, lambda: T.DIAG_SECTIONS.__setitem__("cadence", saved),
                       "UNCATALOGUED diagnostics section cadence")
    T.ENTITY_ATTRS["intel.status"]["zz_stale_text"] = T.N("a text for an attribute that is gone")
    with_text_mutation("a stale entity text", lambda: None, lambda: T.ENTITY_ATTRS["intel.status"].pop("zz_stale_text"),
                       "ORPHAN text (entity layer, intel.status) for attribute zz_stale_text")

    # ---- D-8: the download is read from the new structure; nothing is lost; the one section without a text yet is declared and named ----
    coord_tree = ast.parse((ROOT / COORD).read_text(encoding="utf-8"))
    base_real, extra_real = G.diag_section_keys(coord_tree)
    check("[D-8] the real download: the sections are exactly the keys of the `_base_diagnostics` literal (same order, advice_incidents among them), and `diagnostics` adds only solar_coordination",
          cu.diag_sections == base_real and "advice_incidents" in base_real and set(T.DIAG_SECTIONS) <= set(base_real) and extra_real == ["solar_coordination"], f"{base_real} {extra_real}")
    check("[D-8] solar_coordination is conditional and declared pending (no text yet): not a section of the catalogue, named by the universe; every other key is a section",
          cu.diag_conditional == ["solar_coordination"] and cu.diag_pending == ["solar_coordination"] and "solar_coordination" not in cu.diag_sections and G.DIAG_TEXT_PENDING == ("solar_coordination",),
          f"{cu.diag_conditional} {cu.diag_pending}")
    rc_n, out_n = run_tool("geek_mode_coverage.py", "--check")
    check("[D-8] the tool says in its output that the pending section has no text and no catalogue entry yet (a note, not a failure)", rc_n == 0 and "NOTE" in out_n and "solar_coordination" in out_n and "DIAG_TEXT_PENDING" in out_n, out_n[-300:])

    def dsk(src: str):
        return G.diag_section_keys(ast.parse(src))

    def dsk_refused(src: str) -> bool:
        try:
            dsk(src)
        except G.UniverseError as exc:
            return "cannot read" in str(exc)
        return False

    BASE = "class C:\n    def _base_diagnostics(self):\n        return {\"a\": 1, \"b\": {\"x\": 2}}\n"
    check("[D-8] shape (a): `diagnostics` returns the literal (the tree before the solar notebook)", dsk("class C:\n    def diagnostics(self):\n        return {\"a\": 1, \"b\": 2}\n") == (["a", "b"], []))
    check("[D-8] shape (b): the base literal and a key added under an `if`, a second key outside it, a docstring allowed",
          dsk(BASE + "    def diagnostics(self):\n        \"doc\"\n        out = self._base_diagnostics()\n        if self.on:\n            out[\"c\"] = 1\n        out[\"d\"] = 2\n        return out\n") == (["a", "b"], ["c", "d"]))
    check("[D-8] shape (b) with nothing added: the base keys only", dsk(BASE + "    def diagnostics(self):\n        out = self._base_diagnostics()\n        return out\n") == (["a", "b"], []))
    check("[D-8] the dict literal returned by a function defined INSIDE the base is not taken for the download",
          dsk("class C:\n    def _base_diagnostics(self):\n        def inner():\n            return {\"zz\": 1}\n        return {\"a\": inner()}\n    def diagnostics(self):\n        out = self._base_diagnostics()\n        return out\n") == (["a"], []))
    for label, src in (
            ("an update() on the result", BASE + "    def diagnostics(self):\n        out = self._base_diagnostics()\n        out.update({\"c\": 1})\n        return out\n"),
            ("a key that is not a literal", BASE + "    def diagnostics(self):\n        out = self._base_diagnostics()\n        out[self.k] = 1\n        return out\n"),
            ("a returned dict instead of the result", BASE + "    def diagnostics(self):\n        out = self._base_diagnostics()\n        return {\"a\": 1}\n"),
            ("the result never returned", BASE + "    def diagnostics(self):\n        out = self._base_diagnostics()\n        out[\"c\"] = 1\n"),
            ("the base is not called", BASE + "    def diagnostics(self):\n        out = {}\n        out[\"c\"] = 1\n        return out\n"),
            ("a base that returns something that is not a literal", "class C:\n    def _base_diagnostics(self):\n        return dict(a=1)\n    def diagnostics(self):\n        out = self._base_diagnostics()\n        return out\n"),
            ("a base literal with an unpacking", "class C:\n    def _base_diagnostics(self):\n        return {**self.x, \"a\": 1}\n    def diagnostics(self):\n        out = self._base_diagnostics()\n        return out\n"),
            ("a dict literal with a key that is not a string", "class C:\n    def diagnostics(self):\n        return {1: 1}\n"),
            ("two methods called diagnostics", "class C:\n    def diagnostics(self):\n        return {\"a\": 1}\nclass D:\n    def diagnostics(self):\n        return {\"b\": 1}\n"),
            ("no method called diagnostics", "class C:\n    def other(self):\n        return {\"a\": 1}\n")):
        check(f"[D-8] refused with the finding (the shape cannot be read): {label}", dsk_refused(src))
    saved_pending = G.DIAG_TEXT_PENDING
    T.DIAG_SECTIONS["solar_coordination"] = "x"
    with_text_mutation("[D-8] a text for a section that is still listed as pending (remove the entry so the section is catalogued)", lambda: None, lambda: T.DIAG_SECTIONS.pop("solar_coordination"),
                       "DIAG_TEXT_PENDING lists solar_coordination, which has a text now")
    G.DIAG_TEXT_PENDING = saved_pending + ("zz_gone_pending",)
    try:
        with_text_mutation("[D-8] a pending entry for a section the diagnostics method does not add", lambda: None, lambda: None, "DIAG_TEXT_PENDING lists zz_gone_pending")
    finally:
        G.DIAG_TEXT_PENDING = saved_pending
    G.DIAG_TEXT_PENDING = ()
    try:
        cu_open = G.build_universe()
        try:
            G.build_catalogue(cu_open, T)
            check("[D-8] without the pending declaration the same section is UNCATALOGUED (the declaration is the only thing that lets it through)", False, "no error raised")
        except G.CoverageError as exc:
            check("[D-8] without the pending declaration the same section is UNCATALOGUED (the declaration is the only thing that lets it through)",
                  "UNCATALOGUED diagnostics section solar_coordination" in str(exc) and cu_open.diag_pending == [] and "solar_coordination" in cu_open.diag_sections, str(exc)[:200])
    finally:
        G.DIAG_TEXT_PENDING = saved_pending
    # ---- a text that arrives with ANOTHER change (blocker B1 of the merge rehearsal of 25 Nov 2026: the Ghost update adds the diagnostics
    # section advice_incidents, which has a text here; on a tree without that section the text must change nothing, on a tree with it the
    # text must be used, and neither case may hide a missing text) ----
    ARR = T.DIAG_SECTIONS_ARRIVING
    FIXED_SENTENCE = " Not in any state or attribute: showing it would need a new read-only diagnostic entity (a contract change request)."
    check("[arriving] the arriving texts are exactly one, for advice_incidents (a new entry is a deliberate edit of this pin)", sorted(ARR) == ["advice_incidents"], str(sorted(ARR)))
    check("[arriving] the text is plain ASCII, a sentence or more, and its note stays under the card's 400-character cut (cleanText)",
          all(isinstance(t, str) and t.isascii() and t.strip().endswith(".") and len(t) + len(FIXED_SENTENCE) <= 400 for t in ARR.values()),
          str({k: len(v) + len(FIXED_SENTENCE) for k, v in ARR.items()}))
    check("[arriving] it says what the section shows and what it does not prove (no proof of a complete log) and that nothing is applied",
          all(w in ARR["advice_incidents"] for w in ("failed", "read back", "no proof", "Nothing is applied")))
    check("[arriving] it names no site value: no entity id, no address, no digit run (the privacy suite scans the same file)",
          not re.search(r"[a-z0-9_]+\.[a-z0-9_]+_[a-z0-9_]+|\d{3,}|://", ARR["advice_incidents"]))
    SEC = "advice_incidents"
    real_has = SEC in cu.diag_sections        # False on a tree without the Ghost update's code, True on a tree that has it (a merged tree)
    cu_without = dataclasses.replace(cu, diag_sections=[k for k in cu.diag_sections if k != SEC])
    cu_with = dataclasses.replace(cu, diag_sections=cu_without.diag_sections + [SEC])
    ex_here = {e["id"]: e for e in cat["exceptions"]}
    check("[arriving] on this tree the committed catalogue holds the advice_incidents exception exactly when the code has the section",
          (f"diag.{SEC}" in ex_here) == real_has, f"code has it: {real_has}; catalogue has it: {f'diag.{SEC}' in ex_here}")
    check("[arriving] and the arriving table is not an orphan: the texts build the committed catalogue byte for byte",
          G._json_bytes(G.build_catalogue(cu, T), 4) == (ROOT / G.CATALOGUE_REL).read_bytes())
    built, built_without = G.build_catalogue(cu_with, T), G.build_catalogue(cu_without, T)
    ex_built = {e["id"]: e for e in built["exceptions"]}
    ex_without = {e["id"]: e for e in built_without["exceptions"]}
    check("[arriving] on a tree without the section the text is unused: no advice_incidents exception, the other exceptions as they are",
          f"diag.{SEC}" not in ex_without and [e for e in cat["exceptions"] if e["id"] != f"diag.{SEC}"] == built_without["exceptions"])
    check("[arriving] on a tree whose code has the section the text is used: one more exception, advice_incidents, not shown in any state",
          set(ex_built) - set(ex_without) == {f"diag.{SEC}"} and set(ex_without) <= set(ex_built)
          and ex_built[f"diag.{SEC}"]["reason"] == "not_exposed_in_states" and ex_built[f"diag.{SEC}"]["what"] == f"Diagnostics download section '{SEC}'",
          str(set(ex_built) ^ set(ex_without)))
    check("[arriving] its note is the arriving text plus the fixed sentence of every unshown section, and fits the card's 400 characters",
          ex_built[f"diag.{SEC}"]["note"] == ARR[SEC] + FIXED_SENTENCE and len(ex_built[f"diag.{SEC}"]["note"]) <= 400)
    check("[arriving] every other part of the catalogue and every other exception is exactly as without it (sorted in place)",
          {k: v for k, v in built.items() if k != "exceptions"} == {k: v for k, v in built_without.items() if k != "exceptions"}
          and [e for e in built["exceptions"] if e["id"] != f"diag.{SEC}"] == built_without["exceptions"]
          and [e["id"] for e in built["exceptions"]] == sorted(e["id"] for e in built["exceptions"]))
    check("[arriving] the catalogue it builds is valid (ecco-geek-catalogue/1) and passes the coverage function",
          G.validate_catalogue(built) == [] and G.coverage_problems(built, cu_with) == [], str(G.validate_catalogue(built)[:2]))

    def refuse(label, universe, expect):
        try:
            G.build_catalogue(universe, T)
            check(f"[arriving] mutation '{label}' is refused", False, "no error raised")
        except G.CoverageError as exc:
            check(f"[arriving] mutation '{label}': {expect!r}", expect in str(exc), str(exc)[:300])

    saved_arr = ARR.pop(SEC)
    try:
        refuse("a section the code has with no text in either table (the failure this change fixes: UNCATALOGUED)", cu_with,
               f"UNCATALOGUED diagnostics section {SEC}")
        T.DIAG_SECTIONS[SEC] = saved_arr
        refuse("the same text moved to DIAG_SECTIONS while the code lacks the section (still an orphan: only the arriving table waits)", cu_without,
               f"ORPHAN text for diagnostics section {SEC}")
    finally:
        T.DIAG_SECTIONS.pop(SEC, None)
        ARR[SEC] = saved_arr
    T.DIAG_SECTIONS[SEC] = "A second text for the same section."
    try:
        refuse("a key in both tables", cu_with, "has a text in DIAG_SECTIONS and in DIAG_SECTIONS_ARRIVING")
    finally:
        T.DIAG_SECTIONS.pop(SEC)
    ARR["zz_blank"] = "  "
    try:
        refuse("an empty arriving text, even on a tree that lacks the section", cu_without, "DIAG_SECTIONS_ARRIVING zz_blank: must be a non-empty text")
    finally:
        ARR.pop("zz_blank")
    ARR["zz_not_here"] = "A text for a section no code has."
    try:
        built_zz = G.build_catalogue(cu_without, T)
        check("[arriving] an arriving text for a section the code lacks is unused (not an exception, not an error)",
              "diag.zz_not_here" not in {e["id"] for e in built_zz["exceptions"]} and G._json_bytes(built_zz, 4) == G._json_bytes(built_without, 4))
    finally:
        ARR.pop("zz_not_here")
    check("[arriving] after these mutations the arriving table is as written", sorted(ARR) == [SEC] and ARR[SEC] == saved_arr and SEC not in T.DIAG_SECTIONS)

    # the same, end to end: a scratch copy of the code that HAS the section (this tree's code if it has it, else the coordinator with the
    # section added), run through the tool as CI runs it. Against a catalogue and ledger that describe the tree WITHOUT the section, --check
    # says DRIFT (not UNCATALOGUED); the regeneration the message asks for writes the exception, and --check then passes. That regeneration
    # is the step a merge of this change with the Ghost update needs (docs, section 23). On a tree that has the section already, the
    # committed files are the regenerated ones, so --check passes at once and the regeneration changes nothing.
    d, o = scratch_dir(), scratch_dir()
    try:
        copy_read_set(d)
        if not real_has:
            patch_file(d / "custom_components/ecco_intelligence/coordinator.py", '"mode": MODE, "versions": {"integration_version"',
                       f'"{SEC}": {{}}, "mode": MODE, "versions": {{"integration_version"')
        copy_outputs(o)
        rc, out = run_tool("geek_mode_coverage.py", "--check", "--repo-root", str(d), "--out-root", str(o))
        if real_has:
            check("[arriving] scratch tree with the section, committed files already regenerated: --check passes", rc == 0, out[-300:])
        else:
            check("[arriving] scratch tree with the section: --check is DRIFT on the catalogue and the ledger, not UNCATALOGUED",
                  rc == 1 and "UNCATALOGUED" not in out and "DRIFT" in out and "intelligence.catalogue.json" in out
                  and "GEEK_MODE_COVERAGE_LEDGER_intelligence.md" in out, out[-400:])
        rc, out = run_tool("geek_mode_coverage.py", "--repo-root", str(d), "--out-root", str(o))
        check("[arriving] scratch tree with the section: the regeneration writes the three files", rc == 0 and out.count("wrote ") == 3, out[-300:])
        rc, out = run_tool("geek_mode_coverage.py", "--check", "--repo-root", str(d), "--out-root", str(o))
        check("[arriving] then --check passes (negative control of the DRIFT line above)", rc == 0, out[-300:])
        exc_scratch = {e["id"]: e for e in json.loads((o / G.CATALOGUE_REL).read_bytes())["exceptions"]}
        check("[arriving] the regenerated catalogue holds the one advice_incidents exception, with the arriving text, and no other change to the exceptions",
              set(exc_scratch) - set(ex_without) == {f"diag.{SEC}"} and set(ex_without) <= set(exc_scratch)
              and exc_scratch[f"diag.{SEC}"]["note"] == ARR[SEC] + FIXED_SENTENCE, str(set(exc_scratch) ^ set(ex_without)))
    finally:
        cleanup(d, o)
    check("after the mutations the texts build the committed catalogue again", G._json_bytes(G.build_catalogue(cu, T), 4) == (ROOT / G.CATALOGUE_REL).read_bytes())
finally:
    cleanup(S1, O1)

# ===========================================================================
print("")
print("[6] review round 4: the three package files fail closed (every top-level key and every template kind is modelled or refused)")
# ===========================================================================
main_real, pre_real = G._package_entities(ROOT)
check("the real packages give 5 presentation entities (pause helper, watchdog, three alert automations) and 1 prefs helper",
      sorted(f"{d}.{o}" for d, o, _s, _n in main_real) == ["automation.ecco_intel_alert_no_fresh_intelligence_result", "automation.ecco_intel_alert_output_not_recognised",
                                                          "automation.ecco_intel_alert_self_test_failed", "binary_sensor.ecco_intel_watchdog_fresh", "input_boolean.ecco_intel_paused"]
      and [f"{d}.{o}" for d, o, _s, _n in pre_real] == ["input_number.ecco_advisory_reserve_raise_pct"], str(main_real)[:200])
check("the tool names the files and keys it models (the allowlist is data, not a skip list)",
      G.PACKAGE_MAIN_KEYS == ("input_boolean", "template", "automation") and G.PACKAGE_PREFS_KEYS == ("input_number",) and G.PACKAGE_DASHBOARD_KEYS == ("lovelace",)
      and G.TEMPLATE_BLOCK_KEYS == ("binary_sensor",) and len(G.PACKAGE_FILES) == 3)


def pkg_scratch() -> Path:
    d = scratch_dir()
    for rel in G.PACKAGE_FILES:
        (d / rel).parent.mkdir(parents=True, exist_ok=True)
        (d / rel).write_bytes((ROOT / rel).read_bytes())
    return d


def pkg_case(label: str, edits, expect: str | None) -> None:
    """edits: [(relative path, old, new)] ('APPEND' appends `new`; 'NEWFILE' writes it; 'DELETE' removes the file). expect None means: the walk must pass."""
    d = pkg_scratch()
    try:
        for rel, old, new in edits:
            f = d / rel
            if old == "APPEND":
                f.write_text(f.read_text(encoding="utf-8") + new, encoding="utf-8", newline="\n")
            elif old == "NEWFILE":
                f.write_text(new, encoding="utf-8", newline="\n")
            elif old == "DELETE":
                f.unlink()
            elif old == "REPLACEALL":
                f.write_text(new, encoding="utf-8", newline="\n")
            else:
                patch_file(f, old, new)
        try:
            G._package_entities(d)
            ok, detail = expect is None, "no error raised" if expect is not None else ""
        except G.UniverseError as exc:
            ok, detail = expect is not None and expect in str(exc), str(exc)[:300]
        check(f"package case '{label}' " + ("passes" if expect is None else f"is refused with {expect!r}"), ok, detail)
    finally:
        cleanup(d)


MAIN, PREFS, DASH = G.PACKAGE_MAIN_REL, G.PACKAGE_PREFS_REL, G.PACKAGE_DASHBOARD_REL
pkg_case("unchanged copy (negative control)", [], None)
pkg_case("a harmless comment added (negative control)", [(MAIN, "APPEND", "\n# a comment changes nothing\n")], None)
pkg_case("a further alert automation (a MODELLED kind passes the walk; the ledger then asks for its text)",
         [(MAIN, "APPEND", '\n  - id: "ecco_intel_alert_zz"\n    alias: "ECCO Intel - alert: zz"\n    triggers: []\n    actions: []\n')], None)
for key in ("input_number", "input_text", "input_select", "input_datetime", "input_button", "counter", "timer", "script", "sensor", "binary_sensor", "group", "scene",
            "homeassistant", "utility_meter", "number", "select", "button", "switch", "mqtt", "shell_command", "rest_command", "lovelace"):
    pkg_case(f"[P3 family] top-level {key} added to the presentation package", [(MAIN, "APPEND", f"\n{key}:\n  ecco_intel_zz_probe:\n    name: zz\n")], f"['{key}'] define entities")
for kind in ("sensor", "number", "select", "button", "image", "weather", "switch", "light"):
    pkg_case(f"[P5 family] template {kind} block added", [(MAIN, "\nautomation:\n", f'\n  - {kind}:\n      - name: "ECCO Intel zz probe"\n        state: "1"\n\nautomation:\n')],
             f"the template block key(s) ['{kind}'] define entities")
pkg_case("[P5 family] a trigger-based template block (trigger plus sensor) names both keys",
         [(MAIN, "\nautomation:\n", '\n  - trigger:\n      - trigger: time\n        at: "00:00:00"\n    sensor:\n      - name: "ECCO Intel zz probe"\n        state: "1"\n\nautomation:\n')],
         "the template block key(s) ['sensor', 'trigger'] define entities")
pkg_case("a template block that also carries a binary sensor and a sensor is still refused",
         [(MAIN, "\nautomation:\n", '\n  - binary_sensor:\n      - name: "ECCO Intel zz b"\n        state: "1"\n    sensor:\n      - name: "ECCO Intel zz s"\n        state: "1"\n\nautomation:\n')],
         "the template block key(s) ['sensor'] define entities")
pkg_case("the prefs package gains another helper kind", [(PREFS, "APPEND", '\ninput_text:\n  ecco_intel_zz_probe:\n    name: zz\n')], "ecco_intelligence_prefs.yaml: the top-level key(s) ['input_text']")
pkg_case("the dashboard registration package gains an entity (it must define none)", [(DASH, "APPEND", '\ninput_boolean:\n  ecco_intel_zz_probe:\n    name: zz\n')],
         "ecco_intelligence_dashboard.yaml: the top-level key(s) ['input_boolean']")
pkg_case("a fourth ECCO Intelligence package file", [("home-assistant/packages/ecco_intel_zz.yaml", "NEWFILE", 'input_text:\n  ecco_intel_zz_probe:\n    name: zz\n')],
         "home-assistant/packages holds the ECCO Intelligence package files")
pkg_case("a fourth package file with another extension", [("home-assistant/packages/ecco_intelligence_zz.yml", "NEWFILE", 'sensor: []\n')],
         "home-assistant/packages holds the ECCO Intelligence package files")
pkg_case("a modelled package file removed", [(PREFS, "DELETE", "")], "home-assistant/packages holds the ECCO Intelligence package files")
pkg_case("an entity id defined twice (two binary sensors with one name)",
         [(MAIN, "\nautomation:\n", '\n  - binary_sensor:\n      - name: "ECCO Intel Watchdog Fresh"\n        state: "1"\n\nautomation:\n')],
         "binary_sensor.ecco_intel_watchdog_fresh is defined more than once")
pkg_case("two names that slug to one entity id", [(MAIN, "\nautomation:\n", '\n  - binary_sensor:\n      - name: "ECCO Intel  Watchdog-Fresh"\n        state: "1"\n\nautomation:\n')],
         "is defined more than once")
pkg_case("a package that is a list, not a mapping", [(MAIN, "REPLACEALL", "- a\n- b\n")], "not a mapping of Home Assistant configuration keys")
pkg_case("template is a mapping, not a list of blocks", [(MAIN, "REPLACEALL", "template:\n  binary_sensor: []\n")], "template is not a list of blocks")
pkg_case("a template block that is text", [(MAIN, "REPLACEALL", "template:\n  - just text\n")], "a template block is not a mapping")
pkg_case("a template binary sensor with no name", [(MAIN, "REPLACEALL", "template:\n  - binary_sensor:\n      - state: '1'\n")], "a template binary_sensor has no usable name")
pkg_case("an automation with no alias", [(MAIN, "REPLACEALL", "automation:\n  - id: ecco_intel_alert_zz\n")], "an automation has no usable alias")
pkg_case("input_boolean that is a list", [(MAIN, "REPLACEALL", "input_boolean:\n  - ecco_intel_paused\n")], "input_boolean is not a mapping of helpers")
pkg_case("input_number that is a list", [(PREFS, "REPLACEALL", "input_number:\n  - a\n")], "input_number is not a mapping of helpers")
pkg_case("an input_boolean spec that is text", [(MAIN, "REPLACEALL", "input_boolean:\n  ecco_intel_paused: yes please\n")], "input_boolean.ecco_intel_paused is not a mapping")

# ===========================================================================
print("")
print("[7] review round 5: no OTHER Home Assistant YAML file may define or name an ecco_intel_ data point (reviewer mutants L05 and L06)")
# ===========================================================================
try:
    real_scanned, real_parsed = G._foreign_definitions(ROOT)
    real_ok, real_detail = True, ""
except G.UniverseError as exc:
    real_scanned, real_parsed, real_ok, real_detail = 0, [], False, str(exc)[:400]
on_disk = sorted(p.relative_to(ROOT).as_posix() for p in (ROOT / "home-assistant").rglob("*") if p.is_file() and p.suffix.lower() in (".yaml", ".yml"))
check("the real tree passes the scan (the negative control: no false positive on the repository's own YAML)", real_ok, real_detail)
check("it reads every YAML file under home-assistant/ except the three modelled package files",
      real_scanned == len(on_disk) - 3 and not set(G.PACKAGE_FILES) & set(real_parsed) and set(G.PACKAGE_FILES) <= set(on_disk), f"{real_scanned} of {len(on_disk)}")
check("it parses only the files that can spell the name at all (the real dashboard and the two prototype files among them), not every file",
      {"home-assistant/dashboards/ecco_intelligence.yaml", "home-assistant/prototypes/intelligence-v1/ecco_intelligence_v1_prototype_dashboard.yaml",
       "home-assistant/prototypes/intelligence-v1/ecco_intelligence_v1_mock_package.yaml"} <= set(real_parsed) and len(real_parsed) < real_scanned, str(real_parsed))
check("the table of the tool is data: the defining keys, the naming keys and the one non-entity parent the repository needs",
      G.DEFINING_VALUE_KEYS == ("unique_id", "object_id", "default_entity_id") and G.NAMING_KEYS == ("name", "alias") and "button_card_templates" in G.NON_ENTITY_PARENT_KEYS)
check("an ecco_intel_ id matches, an ecco_intelligence_ id and a plain word do not",
      all(G.INTEL_OBJECT_RE.match(x) for x in ("ecco_intel_zz", "sensor.ecco_intel_zz", "ecco_intel")) and not any(G.INTEL_OBJECT_RE.match(x) for x in ("ecco_intelligence_status", "sensor.ecco_intelligence_x", "xecco_intel_a", "my_ecco_intel_a")))


def foreign_case(label: str, files: dict, expect: str | None) -> None:
    """files: {relative path: text, or ('append', real relative path, text) to start from the real file}. expect None means the scan must pass."""
    d = pkg_scratch()
    try:
        for rel, spec in files.items():
            f = d / rel
            f.parent.mkdir(parents=True, exist_ok=True)
            if isinstance(spec, tuple):
                f.write_text((ROOT / spec[1]).read_text(encoding="utf-8") + spec[2], encoding="utf-8", newline="\n")
            else:
                f.write_text(spec, encoding="utf-8", newline="\n")
        try:
            G._package_entities(d)
            ok, detail = expect is None, "no error raised" if expect is not None else ""
        except G.UniverseError as exc:
            ok, detail = expect is not None and expect in str(exc), str(exc)[:400]
        check(f"foreign YAML case '{label}' " + ("passes" if expect is None else f"is refused with {expect!r}"), ok, detail)
    finally:
        cleanup(d)


PK = "home-assistant/packages/"
DB = "home-assistant/dashboards/"
foreign_case("no other file at all (negative control)", {}, None)
foreign_case("[L05] an input_text added to ecco_dump_limits.yaml (the real file, with one helper appended)",
             {PK + "ecco_dump_limits.yaml": ("append", PK + "ecco_dump_limits.yaml", "\n# probe\ninput_text:\n  ecco_intel_zz_probe:\n    name: probe\n")},
             "ecco_dump_limits.yaml: input_text.ecco_intel_zz_probe")
foreign_case("[L06] a new package file ecco_zz_probe.yaml with a legacy template sensor",
             {PK + "ecco_zz_probe.yaml": "sensor:\n  - platform: template\n    sensors:\n      ecco_intel_zz_probe:\n        value_template: '1'\n"},
             "ecco_zz_probe.yaml: sensor[0].sensors.ecco_intel_zz_probe")
foreign_case("a template sensor named 'ECCO Intel zz probe' in another package", {PK + "ecco_zz.yaml": "template:\n  - sensor:\n      - name: 'ECCO Intel zz probe'\n        state: '1'\n"},
             "template[0].sensor[0].name: ECCO Intel zz probe (a name whose entity id is ecco_intel_...)")
foreign_case("a unique_id alone", {PK + "ecco_zz.yaml": "template:\n  - sensor:\n      - name: 'zz'\n        unique_id: ecco_intel_zz_probe\n        state: '1'\n"}, "unique_id: ecco_intel_zz_probe (an object id)")
foreign_case("an automation alias", {PK + "ecco_zz.yaml": "automation:\n  - alias: 'ECCO Intel - zz probe'\n    triggers: []\n    actions: []\n"}, "automation[0].alias: ECCO Intel - zz probe")
foreign_case("an MQTT object_id", {PK + "ecco_zz.yaml": "mqtt:\n  sensor:\n    - name: zz\n      object_id: ecco_intel_zz_probe\n      state_topic: a/b\n"}, "object_id: ecco_intel_zz_probe")
foreign_case("a default_entity_id with a domain", {PK + "ecco_zz.yaml": "mqtt:\n  sensor:\n    - name: zz\n      default_entity_id: sensor.ecco_intel_zz_probe\n"}, "default_entity_id: sensor.ecco_intel_zz_probe")
foreign_case("a customize entry (a full entity id as a key)", {PK + "ecco_zz.yaml": "homeassistant:\n  customize:\n    sensor.ecco_intel_zz_probe:\n      icon: mdi:flash\n"},
             "homeassistant.customize.sensor.ecco_intel_zz_probe")
foreign_case("a helper two levels down, in a list", {PK + "ecco_zz.yaml": "group:\n  - outer:\n      inner:\n        ecco_intel_zz_probe:\n          entities: []\n"}, "group[0].outer.inner.ecco_intel_zz_probe")
foreign_case("a script", {PK + "ecco_zz.yaml": "script:\n  ecco_intel_zz_probe:\n    sequence: []\n"}, "script.ecco_intel_zz_probe")
foreign_case("a key in a dashboard file (a dashboard defines no entity)", {DB + "ecco_zz.yaml": "title: x\nviews: []\necco_intel_zz_probe: 1\n"}, "ecco_zz.yaml: ecco_intel_zz_probe")
foreign_case("a unique_id in a dashboard file", {DB + "ecco_zz.yaml": "views:\n  - cards:\n      - type: x\n        unique_id: ecco_intel_zz_probe\n"}, "unique_id: ecco_intel_zz_probe")
foreign_case("a file under home-assistant/prototypes", {"home-assistant/prototypes/zz/mock.yaml": "input_boolean:\n  ecco_intel_zz_probe:\n    name: zz\n"}, "prototypes/zz/mock.yaml: input_boolean.ecco_intel_zz_probe")
foreign_case("a .yml extension", {PK + "ecco_zz.yml": "input_number:\n  ecco_intel_zz_probe:\n    min: 0\n    max: 1\n"}, "ecco_zz.yml: input_number.ecco_intel_zz_probe")
foreign_case("a second document of a multi-document file", {PK + "ecco_zz.yaml": "input_boolean: {}\n---\ninput_text:\n  ecco_intel_zz_probe:\n    name: zz\n"}, "input_text.ecco_intel_zz_probe")
foreign_case("an upper-case key", {PK + "ecco_zz.yaml": "input_text:\n  ECCO_INTEL_zz_probe:\n    name: zz\n"}, "input_text.ECCO_INTEL_zz_probe")
foreign_case("a file that mentions the name and cannot be parsed", {PK + "ecco_zz.yaml": "input_text: [ecco_intel_zz_probe\n  name: : :\n"}, "spells ecco_intel but does not parse as YAML")
foreign_case("several findings: the first eight are named and the rest counted",
             {PK + "ecco_zz.yaml": "input_text:\n" + "".join(f"  ecco_intel_zz_{i}:\n    name: zz\n" for i in range(11))}, "; and 3 more")
# what must NOT be refused: references, labels, template libraries, and the other family
foreign_case("an automation that only REFERENCES the entities (entity_id values, a template, a trigger list)",
             {PK + "ecco_zz.yaml": "automation:\n  - alias: 'Zz watcher'\n    triggers:\n      - trigger: state\n        entity_id: sensor.ecco_intel_status\n    actions:\n      - action: persistent_notification.create\n        data:\n          message: \"{{ states('sensor.ecco_intel_status') }} / {{ states('input_boolean.ecco_intel_paused') }}\"\n"}, None)
foreign_case("a dashboard card with a display name that slugs to ecco_intel_ and an entity reference (a label, not an entity)",
             {DB + "ecco_zz.yaml": "title: x\nviews:\n  - cards:\n      - type: tile\n        entity: sensor.ecco_intel_status\n        name: 'ECCO Intel status'\n"}, None)
foreign_case("a button-card template library named ecco_intel_block (the prototype dashboard's own shape)",
             {DB + "ecco_zz.yaml": "button_card_templates:\n  ecco_intel_block:\n    show_name: false\nviews: []\n"}, None)
foreign_case("a template library deeper down is still a library", {DB + "ecco_zz.yaml": "x:\n  decluttering_templates:\n    ecco_intel_block:\n      card: {}\nviews: []\n"}, None)
foreign_case("the other family: ecco_intelligence_* ids and names (the prototype mock package)",
             {"home-assistant/prototypes/zz/mock.yaml": "template:\n  - sensor:\n      - name: 'ECCO Intelligence status'\n        unique_id: ecco_intelligence_status\n        state: '1'\n"}, None)
foreign_case("a file that does not mention the name is not even parsed (it is not valid YAML, and does not matter)", {PK + "ecco_zz.yaml": "key: [unclosed\n  : :\n"}, None)
foreign_case("a package name 'ECCO Intelligence zz' (the slug is ecco_intelligence_zz: the other family, not ecco_intel_)",
             {PK + "ecco_zz.yaml": "template:\n  - sensor:\n      - name: 'ECCO Intelligence zz'\n        state: '1'\n"}, None)
foreign_case("an entity of another family whose name merely contains ecco_intel later on", {PK + "ecco_zz.yaml": "input_boolean:\n  my_ecco_intel_flag:\n    name: 'x'\n"}, None)

# ===========================================================================
print("")
print("[8] review round 6: a dashboard is decided by WHERE the file is, never by what it holds (reviewer mutant N-L11)")
# ===========================================================================
REG = G.PACKAGE_DASHBOARD_REL
PROTO = "home-assistant/prototypes/intelligence-v1/"
NL11 = "views: []\ntemplate:\n  - sensor:\n      - name: 'ECCO Intel zz probe'\n        state: '1'\n"
foreign_case("[N-L11] a new package file with a top-level views key and a template sensor named 'ECCO Intel zz probe'", {PK + "ecco_zz_views.yaml": NL11}, "carries a top-level `views:` key")
foreign_case("[N-L11] the same with the views key last", {PK + "ecco_zz_views.yaml": NL11.split("\n", 1)[1] + "views: []\n"}, "carries a top-level `views:` key")
foreign_case("[N-L11] the views key in flow style (a text search for a line start cannot see it; the parsed file can)",
             {PK + "ecco_zz_views.yaml": "{views: [], template: [{sensor: [{name: 'ECCO Intel zz probe', state: '1'}]}]}\n"}, "carries a top-level `views` key")
foreign_case("a views key in a package that does not even spell ecco_intel is refused too (a package is not a dashboard)", {PK + "ecco_zz_views.yaml": "views: []\n"}, "carries a top-level `views:` key")
foreign_case("a views key in an indented position is not a top-level key of the package (negative control)", {PK + "ecco_zz_views.yaml": "input_boolean:\n  zz:\n    name: zz\n    views: []\n"}, None)
foreign_case("a package with no views key and a name that slugs to ecco_intel_ is still refused (the control of N-L11)",
             {PK + "ecco_zz_views.yaml": NL11.split("\n", 1)[1]}, "(a name whose entity id is ecco_intel_...)")
foreign_case("a file in a prototype folder that is not on the list, with a views key and a name that slugs to ecco_intel_, is checked as what it is (not a dashboard)",
             {"home-assistant/prototypes/zz/dash.yaml": NL11}, "(a name whose entity id is ecco_intel_...)")
foreign_case("the listed prototype dashboard may carry the label (it is on the list, by its path)",
             {PROTO + "ecco_intelligence_v1_prototype_dashboard.yaml": "title: x\nviews:\n  - cards:\n      - type: tile\n        entity: sensor.ecco_intel_status\n        name: 'ECCO Intel status'\n"}, None)
foreign_case("a file under dashboards/ with no views key at all is still a dashboard (by where it is): a label is only a label",
             {DB + "ecco_zz.yaml": "cards:\n  - type: tile\n    entity: sensor.ecco_intel_status\n    name: 'ECCO Intel status'\n"}, None)
REGISTRATION = "lovelace:\n  dashboards:\n    ecco-zz:\n      mode: yaml\n      title: zz\n      filename: \"%s\"\n"
foreign_case("the real registration points at the real dashboard (negative control: nothing changes)", {}, None)
foreign_case("a registration that points at a file the registration names makes that file a dashboard (a label there is a label)",
             {REG: REGISTRATION % "ecco/prototypes/zz/registered.yaml", "home-assistant/prototypes/zz/registered.yaml": "cards:\n  - type: tile\n    name: 'ECCO Intel status'\n"}, None)
foreign_case("the same file with no registration is checked as what it is (the control of the line above)",
             {"home-assistant/prototypes/zz/registered.yaml": "cards:\n  - type: tile\n    name: 'ECCO Intel status'\n"}, "(a name whose entity id is ecco_intel_...)")
foreign_case("a registration that points into packages/ is refused: a package cannot be a dashboard", {REG: REGISTRATION % "ecco/packages/ecco_zz.yaml"}, "a package cannot be a dashboard")
foreign_case("a registration that leaves the repository is refused", {REG: REGISTRATION % "ecco/../../x.yaml"}, "leaves the repository")
foreign_case("a registration with a file name that is not under ecco/ is ignored (nothing to read)", {REG: REGISTRATION % "elsewhere/x.yaml"}, None)
check("the location table is data: dashboards/ and the one prototype dashboard", G.DASHBOARD_DIR_REL == "home-assistant/dashboards/" and G.PROTOTYPE_DASHBOARD_RELS == (PROTO + "ecco_intelligence_v1_prototype_dashboard.yaml",))
check("the real registration resolves to the real dashboard file", G._registered_dashboard_files(ROOT) == {"home-assistant/dashboards/ecco_intelligence.yaml"}, str(G._registered_dashboard_files(ROOT)))
check("every file the tool would take for a dashboard exists on disk (a stale list entry is an error)", all((ROOT / r).is_file() for r in G.PROTOTYPE_DASHBOARD_RELS))
check("no file under home-assistant/packages/ holds a top-level views key (the real tree)",
      not any(G.VIEWS_KEY_RE.search(p.read_text(encoding="utf-8")) for p in (ROOT / "home-assistant" / "packages").glob("*.y*ml")))

print("")
if FAILURES:
    print(f"{len(FAILURES)} check(s) FAILED:")
    for f in FAILURES:
        print(f"  - {f}")
    sys.exit(1)
print("all checks passed")
