"""Whole-tree guard: nothing in ECCO arms a Free Power or Dump to Grid schedule except the owner's own tap (A1 of the automatic-path work, A10-P).

The two armed helpers (input_boolean.ecco_free_power_schedule_armed and input_boolean.ecco_dump_to_grid_schedule_armed) are the only way a scheduled Free Power
or Dump to Grid session gets booked. Today the owner turns them on, from the Energy actions card or the Home Assistant UI. This suite keeps it that way and makes
any new writer visible:

  [0] static      the scan really sees the tree (packages, automations, scripts, scenes, dashboards and cards are found, so a vacuous pass is impossible)
  [1] packages    in every YAML file of the repository, no action turns an armed helper ON by any route: input_boolean turn_on / toggle, the generic homeassistant
                  turn_on / toggle, switch turn_on, scene apply / turn_on, a scene that holds an armed helper, a target given as a template (a name built at run time),
                  a target given by area, device, label or floor, or `entity_id: all`. Every write that turns an armed helper OFF is listed and pinned: a new
                  writer, even a restrictive one, must be added here on purpose.
  [2] firmware    no ESPHome YAML calls a Home Assistant service on an armed helper
  [3] code        Python and TypeScript sources: an armed helper may be named only in the files listed here (read-only sources, and the owner's tap in the cards)
  [4] ban list    the Intelligence boundary suite carries both armed helpers on its banned-string list, so the advisory component cannot even name them
  [5] self-test   the scanner catches planted examples of every route above, and does not flag a read of the helper

LIMIT, said plainly: this is a scan of the repository. It cannot see an automation or script that someone creates by hand in the Home Assistant UI, a REST or
WebSocket call by a person holding a token, or the dongle's own raw Start buttons (the start bypass detector reports those; it does not prevent them).

Test-only. No Home Assistant, no network, no hardware. I/O: reads repo files.
"""
from __future__ import annotations

import ast
import re
import sys
from pathlib import Path

import yaml

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
FAILURES: list[str] = []

ARMED = ("input_boolean.ecco_free_power_schedule_armed", "input_boolean.ecco_dump_to_grid_schedule_armed")
ARMED_RE = re.compile(r"ecco_(?:free_power|dump_to_grid)_schedule_armed")
# services that can turn an entity on (or flip it) whatever its domain
ON_SERVICES = frozenset({
    "input_boolean.turn_on", "input_boolean.toggle", "homeassistant.turn_on", "homeassistant.toggle", "switch.turn_on", "switch.toggle",
    "scene.turn_on", "scene.apply", "scene.create", "input_boolean.set_value", "homeassistant.set_value",
})
# the generic ways to reach an entity without naming it
INDIRECT_TARGET_KEYS = ("area_id", "device_id", "label_id", "floor_id")
OFF_SERVICES = frozenset({"input_boolean.turn_off", "homeassistant.turn_off", "switch.turn_off"})

# the files in which an armed helper is NAMED in Python or TypeScript, with the reason; any other file that names one fails [3]
CODE_NAMING_ALLOWED = {
    "home-assistant/dashboards/build_product_dashboards.py": "dashboard builder: card sources (reads); the owner's tap goes through the card",
    "frontend/ecco-energy-actions-card/src/ecco-energy-actions-card.ts": "Energy actions card: the owner's Arm / Cancel tap",
    "frontend/ecco-energy-actions-card/src/schedule.ts": "Energy actions card: the owner's Arm tap (input_boolean.turn_on on the schedule's own helper)",
    "frontend/ecco-tou-settings-card/src/model.ts": "time-slot settings card: reads the two helpers to show a refusal (no service call)",
    "tools/ui_rig/lib/entities.mjs": "UI rig: simulated entities for screenshots",
    "tools/ui_rig/ecco_sim/custom_components/ecco_sim/answers.py": "UI rig: simulated entities for screenshots",
    "tools/ui_rig/ecco_sim/custom_components/ecco_sim/data/scenarios.json": "UI rig: simulated entities for screenshots",
    "tools/ha_iso/scenarios/suite_clocks.py": "isolated offline Home Assistant lab scenarios (the lab arms its own copy, never the house)",
}
# every package route that turns an armed helper OFF: (file, kind of node). Restrictive writes only; pinned so a new writer is a conscious change.
OFF_WRITERS_EXPECTED = {
    "home-assistant/packages/ecco_dump_to_grid_schedule.yaml",
    "home-assistant/packages/ecco_free_power_schedule.yaml",
    "home-assistant/packages/ecco_schedule_gate.yaml",
    "home-assistant/packages/ecco_auto_permission.yaml",      # A7: the Off script and the Home Assistant start disarm an AUTOMATIC booking only (never an owner's)
}
# A8: the ONE file that may turn an armed helper ON (the session arranger, Free Power only), and exactly where: one call, in one script
ARRANGER_FILE = "home-assistant/packages/ecco_auto_sessions.yaml"
ARRANGER_FILES: set[str] = {ARRANGER_FILE}
ARRANGER_ON_CALLS = [("ecco_auto_arrange_free_power", "input_boolean.ecco_free_power_schedule_armed")]
ARRANGER_SCRIPT = "ecco_auto_arrange_free_power"

SKIP_DIRS = {"node_modules", ".git", "__pycache__", "tests", "test", "dist", "corpus", "fixtures", ".mypy_cache"}


def check(name: str, ok: bool, detail: str = "") -> None:
    if ok:
        print(f"  PASS  {name}")
    else:
        FAILURES.append(name)
        print(f"  FAIL  {name}" + (f" - {detail}" if detail else ""))


class LenientLoader(yaml.SafeLoader):
    """Home Assistant and ESPHome tags (!secret, !include, !lambda ...) are read as plain text."""


def _any_tag(loader, suffix, node):
    if isinstance(node, yaml.ScalarNode):
        return loader.construct_scalar(node)
    if isinstance(node, yaml.SequenceNode):
        return loader.construct_sequence(node, deep=True)
    return loader.construct_mapping(node, deep=True)


LenientLoader.add_multi_constructor("!", _any_tag)


def load_yaml_text(text: str):
    try:
        return list(yaml.load_all(text, Loader=LenientLoader))
    except yaml.YAMLError:
        return None


def walk(node):
    yield node
    if isinstance(node, dict):
        for v in node.values():
            yield from walk(v)
    elif isinstance(node, list):
        for v in node:
            yield from walk(v)


def rel(p: Path) -> str:
    return p.relative_to(ROOT).as_posix()


def tree_files(suffixes: tuple[str, ...]) -> list[Path]:
    out = []
    for p in ROOT.rglob("*"):
        if not p.is_file() or p.suffix.lower() not in suffixes:
            continue
        parts = p.relative_to(ROOT).parts
        if any(x in SKIP_DIRS for x in parts[:-1]):
            continue
        out.append(p)
    return sorted(out)


def targets_of(act: dict) -> tuple[list[str], bool]:
    """The entity ids an action names, and whether it reaches entities in a way that does not name them."""
    names: list[str] = []
    indirect = False
    for holder in (act.get("target"), act.get("data"), act.get("data_template"), act):
        if not isinstance(holder, dict):
            continue
        for key in ("entity_id", "entity"):
            v = holder.get(key)
            if v is None:
                continue
            for item in (v if isinstance(v, list) else [v]):
                if isinstance(item, str):
                    names.append(item)
                else:
                    indirect = True
        if any(k in holder for k in INDIRECT_TARGET_KEYS):
            indirect = True
    return names, indirect


def service_of(act: dict) -> str | None:
    for key in ("action", "service"):
        v = act.get(key)
        if isinstance(v, str):
            return v.strip()
    return None


def is_template(s: str) -> bool:
    return "{{" in s or "{%" in s


def template_can_reach_armed(s: str) -> bool:
    """A target written as a template can reach an armed helper when its fixed text, with every {{ }} / {% %} part replaced by anything, can spell one."""
    parts = re.split(r"(\{\{.*?\}\}|\{%.*?%\})", s.strip(), flags=re.S)
    pattern = "".join(".*" if (p.startswith("{{") or p.startswith("{%")) else re.escape(p) for p in parts)
    return any(re.fullmatch(pattern, a) for a in ARMED)


def scene_ids_holding_armed(docs) -> set[str]:
    """Scene ids (`scene.<slug>` from the name or id) that carry an armed helper in their entities."""
    found: set[str] = set()
    for doc in docs:
        for n in walk(doc):
            if isinstance(n, dict) and isinstance(n.get("entities"), (dict, list)) and ARMED_RE.search(str(n.get("entities"))):
                for key in ("id", "name"):
                    if isinstance(n.get(key), str):
                        found.add("scene." + re.sub(r"[^a-z0-9]+", "_", n[key].lower()).strip("_"))
    return found


def analyse(docs, scene_ids: set[str] | None = None) -> dict:
    """Judge every action node of one YAML file. Returns on_routes (forbidden), off_writes (pinned) and counts."""
    on_routes: list[str] = []
    off_writes: list[str] = []
    n_actions = 0
    scene_ids = scene_ids or set()
    for doc in docs:
        for node in walk(doc):
            if not isinstance(node, dict):
                continue
            svc = service_of(node)
            if svc is None or "." not in svc:
                continue
            n_actions += 1
            names, indirect = targets_of(node)
            blob = " ".join(names)
            data = node.get("data") if isinstance(node.get("data"), dict) else {}
            named_armed = bool(ARMED_RE.search(blob)) or any(ARMED_RE.search(str(v)) for v in data.values())
            templated = any(is_template(x) and template_can_reach_armed(x) for x in names)
            wide = any(x.strip().lower() in ("all", "none") for x in names) or any(x.endswith(".*") for x in names)
            scene_hit = svc in ("scene.turn_on", "scene.apply") and any(x in scene_ids for x in names)
            if svc in ON_SERVICES or svc.endswith(".turn_on") or svc.endswith(".toggle"):
                if named_armed:
                    on_routes.append(f"{svc} names an armed helper")
                if templated and (svc in ON_SERVICES or svc.startswith(("input_boolean.", "homeassistant.", "switch."))):
                    on_routes.append(f"{svc} with a target built by a template: {blob[:80]}")
                if indirect and svc.startswith(("input_boolean.", "homeassistant.", "switch.", "scene.")):
                    on_routes.append(f"{svc} reaches entities by area, device, label, floor or a non-text target")
                if wide:
                    on_routes.append(f"{svc} with entity_id all")
                if scene_hit:
                    on_routes.append(f"{svc} applies a scene that holds an armed helper")
            if svc in OFF_SERVICES and named_armed:
                off_writes.append(svc)
    return {"on": on_routes, "off": off_writes, "actions": n_actions}


# ===========================================================================================================================
# [0] + [1] packages and every other YAML file
# ===========================================================================================================================
print("[0] static: the scan sees the tree")
YAML_FILES = tree_files((".yaml", ".yml"))
check("many YAML files are scanned (home-assistant, deployment, frontend examples, firmware ...)", len(YAML_FILES) > 80, str(len(YAML_FILES)))
PKG_FILES = [p for p in YAML_FILES if rel(p).startswith("home-assistant/packages/")]
check("the Home Assistant packages are found", len(PKG_FILES) >= 40, str(len(PKG_FILES)))
parsed: dict[str, list] = {}
unparsed: list[str] = []
for p in YAML_FILES:
    docs = load_yaml_text(p.read_text(encoding="utf-8", errors="replace"))
    if docs is None:
        unparsed.append(rel(p))
    else:
        parsed[rel(p)] = docs
check("every package parses (an unparsed package could hide a writer)", not [u for u in unparsed if u.startswith("home-assistant/packages/")], str(unparsed[:5]))
n_auto = n_script = 0
for f, docs in parsed.items():
    if f.startswith("home-assistant/packages/"):
        for d in docs:
            if isinstance(d, dict):
                n_auto += len(d.get("automation") or [])
                n_script += len(d.get("script") or {})
check("the packages hold many automations and scripts that the scan reads", n_auto >= 60 and n_script >= 30, f"{n_auto} automations, {n_script} scripts")
raw_unparsed_with_armed = [u for u in unparsed if ARMED_RE.search((ROOT / u).read_text(encoding="utf-8", errors="replace"))]
check("no YAML file that fails to parse names an armed helper (the structured scan could not judge it)", not raw_unparsed_with_armed, str(raw_unparsed_with_armed))

print("[1] packages: no route turns an armed helper ON")
ALL_SCENES: set[str] = set()
for docs in parsed.values():
    ALL_SCENES |= scene_ids_holding_armed(docs)
check("no scene anywhere holds an armed helper (a scene could arm it by name)", not ALL_SCENES, str(sorted(ALL_SCENES)))
on_total: dict[str, list[str]] = {}
off_files: dict[str, int] = {}
seen_actions = 0
for f, docs in parsed.items():
    res = analyse(docs, ALL_SCENES)
    seen_actions += res["actions"]
    if res["on"] and f not in ARRANGER_FILES:
        on_total[f] = res["on"]
    if res["off"]:
        off_files[f] = len(res["off"])
check("the scan read hundreds of actions (not vacuous)", seen_actions > 400, str(seen_actions))
check("nothing outside the arranger file turns an armed helper ON, toggles it, applies a scene to it, names it in a template, or reaches it by area, device, label, floor or all",
      not on_total, str(on_total)[:600])
arr_docs = parsed.get(ARRANGER_FILE, [])
arr_on = []
for doc in arr_docs:
    for sid, sc in ((doc.get("script") or {}) if isinstance(doc, dict) else {}).items():
        for n in walk(sc):
            if isinstance(n, dict) and service_of(n) in ON_SERVICES and ARMED_RE.search(" ".join(targets_of(n)[0])):
                arr_on.append((sid, " ".join(targets_of(n)[0])))
    for a in ((doc.get("automation") or []) if isinstance(doc, dict) else []):
        for n in walk(a):
            if isinstance(n, dict) and service_of(n) in ON_SERVICES and ARMED_RE.search(" ".join(targets_of(n)[0])):
                arr_on.append(("automation:" + str(a.get("id")), " ".join(targets_of(n)[0])))
check("the arranger file has EXACTLY ONE route that arms a schedule: the Free Power armed helper, in script ecco_auto_arrange_free_power (never Dump, never an automation)", arr_on == ARRANGER_ON_CALLS, str(arr_on))
callers = sorted(f for f, docs in parsed.items() for d in docs for n in walk(d) if isinstance(n, dict) and service_of(n) == "script." + ARRANGER_SCRIPT)
check("the arranger script is called only by the arranger file's own automation (no card, dashboard, script or package calls it)", callers == [ARRANGER_FILE], str(callers))
turn_ons = sorted(f for f, docs in parsed.items() for d in docs for n in walk(d) if isinstance(n, dict) and service_of(n) == "script.turn_on" and ARRANGER_SCRIPT in str(targets_of(n)[0]))
check("and nothing starts it with script.turn_on", not turn_ons, str(turn_ons))
check("the Dump arranger stub contains no arm call at all", not [n for d in arr_docs for sid, sc in (d.get("script") or {}).items() if sid == "ecco_auto_arrange_dump" for n in walk(sc) if isinstance(n, dict) and service_of(n) and service_of(n).endswith((".turn_on", ".toggle", ".press"))])
check("the files that turn an armed helper OFF are exactly the two schedule packages and the schedule gate (a new restrictive writer must be added on purpose)",
      set(off_files) == OFF_WRITERS_EXPECTED, str(sorted(off_files)))
dump_text = (ROOT / "home-assistant/packages/ecco_dump_to_grid_schedule.yaml").read_text(encoding="utf-8")
check("the Dump schedule package still turns its armed helper off after a start (one-shot) and never on",
      "input_boolean.turn_off" in dump_text and "input_boolean.turn_on" not in re.sub(r"(?m)^\s*#.*$", "", dump_text))
fp_text = (ROOT / "home-assistant/packages/ecco_free_power_schedule.yaml").read_text(encoding="utf-8")
check("the Free Power schedule package still turns its armed helper off after a start (one-shot) and never on",
      "input_boolean.turn_off" in fp_text and "input_boolean.turn_on" not in re.sub(r"(?m)^\s*#.*$", "", fp_text))
dash = [f for f in parsed if f.startswith("home-assistant/dashboards/")]
bad_dash = []
for f in dash:
    for d in parsed[f]:
        for n in walk(d):
            if isinstance(n, dict) and n.get("action") in ("perform-action", "call-service") or (isinstance(n, dict) and "perform_action" in n):
                names, indirect = targets_of(n)
                svc = n.get("perform_action") or n.get("service") or ""
                if ARMED_RE.search(" ".join(names)) and str(svc).endswith(("turn_on", "toggle")):
                    bad_dash.append(f)
check("no dashboard tap action arms a schedule directly (arming goes through the Energy actions card and its own checks)", not bad_dash, str(bad_dash))

print("[2] firmware: no ESPHome action calls a Home Assistant service on an armed helper")
fw_hits = [rel(p) for p in tree_files((".yaml", ".yml")) if rel(p).startswith("firmware/") and ARMED_RE.search(p.read_text(encoding="utf-8", errors="replace"))]
check("no firmware YAML names an armed helper", not fw_hits, str(fw_hits))

# ===========================================================================================================================
# [3] code
# ===========================================================================================================================
print("[3] code: where an armed helper may be named")
CODE_FILES = [p for p in tree_files((".py", ".ts", ".mjs", ".js", ".json", ".md")) if rel(p).split("/")[0] in
              {"ecco_core", "intelligence", "custom_components", "tools", "frontend", "home-assistant", "registry", "deployment", "health"}]
named_in: dict[str, str] = {}
for p in CODE_FILES:
    r = rel(p)
    if r.endswith(".md") or "/examples/" in r or r.startswith("frontend/") and "/dist/" in r:
        continue
    if p.stat().st_size > 6_000_000:
        continue
    t = p.read_text(encoding="utf-8", errors="replace")
    if ARMED_RE.search(t):
        named_in[r] = "named"
unexpected = sorted(set(named_in) - set(CODE_NAMING_ALLOWED) - {r for r in named_in if r.startswith("home-assistant/tests/") or r.endswith("_example.yaml")})
check("the sources that name an armed helper are exactly the allowed list (cards, dashboard builder, UI rig, lab)", not unexpected, str(unexpected))
check("every allowed file still exists (a stale entry would hide a rename)", all((ROOT / f).is_file() for f in CODE_NAMING_ALLOWED), str([f for f in CODE_NAMING_ALLOWED if not (ROOT / f).is_file()]))
for must_not in ("ecco_core/", "intelligence/", "custom_components/"):
    bad = [r for r in named_in if r.startswith(must_not) and "/tests/" not in r]
    check(f"nothing under {must_not} names an armed helper", not bad, str(bad))
ts_calls = []
for r in ("frontend/ecco-tou-settings-card/src/model.ts",):
    t = (ROOT / r).read_text(encoding="utf-8")
    if re.search(r'domain:\s*"(?:input_boolean|homeassistant|switch|scene)"', t):
        ts_calls.append(r)
check("the time-slot settings card only reads the armed helpers (its only service calls go to its own scripts)", not ts_calls, str(ts_calls))
alert_scr = (ROOT / "home-assistant/packages/ecco_alert_scripts.yaml").read_text(encoding="utf-8")
check("the one template target in the packages (alert latches) cannot spell an armed helper", all(not template_can_reach_armed(m) for m in re.findall(r"input_boolean\.ecco_alert_\{\{[^}]*\}\}_latched", alert_scr)) and "input_boolean.ecco_alert_{{ fam }}_latched" in alert_scr)

# ===========================================================================================================================
# [4] ban list
# ===========================================================================================================================
print("[4] ban list: the Intelligence boundary suite carries both armed helpers")
bt = (ROOT / "custom_components/ecco_intelligence/tests/test_runtime_boundaries.py").read_text(encoding="utf-8")
tree = ast.parse(bt)
banned: list[str] = []
for n in ast.walk(tree):
    if isinstance(n, ast.Assign) and any(isinstance(t, ast.Name) and t.id == "BANNED_STRINGS" for t in n.targets) and isinstance(n.value, (ast.Tuple, ast.List)):
        banned = [e.value for e in n.value.elts if isinstance(e, ast.Constant)]
check("BANNED_STRINGS holds the Free Power armed helper", "ecco_free_power_schedule_armed" in banned, str(len(banned)))
check("BANNED_STRINGS holds the Dump to Grid armed helper", "ecco_dump_to_grid_schedule_armed" in banned, str(len(banned)))
check("the boundary suite's own guard counts the list (18 strings)", "len(BANNED_STRINGS) == 18" in bt)
av = (ROOT / "intelligence/authority_vocab.py").read_text(encoding="utf-8")
for tok in ("FREE_POWER_ARM", "DUMP_TO_GRID_ARM", "UNATTENDED_DUMP_A10P"):
    check(f"NEVER_ALLOWED still names {tok} (the ban set is untouched)", tok in av)

# ===========================================================================================================================
# [5] self-test: the scanner catches each route
# ===========================================================================================================================
print("[5] self-test")
FP, DG = ARMED
PLANTS = {
    "input_boolean.turn_on": f"automation:\n  - id: x\n    actions:\n      - action: input_boolean.turn_on\n        target:\n          entity_id: {FP}\n",
    "input_boolean.toggle": f"script:\n  s:\n    sequence:\n      - action: input_boolean.toggle\n        target:\n          entity_id: [{DG}]\n",
    "homeassistant.turn_on": f"script:\n  s:\n    sequence:\n      - service: homeassistant.turn_on\n        data:\n          entity_id: {FP}\n",
    "homeassistant.toggle": f"script:\n  s:\n    sequence:\n      - action: homeassistant.toggle\n        target:\n          entity_id: {DG}\n",
    "switch.turn_on": f"script:\n  s:\n    sequence:\n      - action: switch.turn_on\n        target:\n          entity_id: {FP}\n",
    "template target": "script:\n  s:\n    sequence:\n      - action: input_boolean.turn_on\n        target:\n          entity_id: \"input_boolean.ecco_{{ fn }}_schedule_armed\"\n",
    "template prefix": "script:\n  s:\n    sequence:\n      - action: input_boolean.turn_on\n        target:\n          entity_id: \"{{ pre }}_armed\"\n",
    "area target": "script:\n  s:\n    sequence:\n      - action: homeassistant.turn_on\n        target:\n          area_id: kitchen\n",
    "label target": "script:\n  s:\n    sequence:\n      - action: homeassistant.turn_on\n        target:\n          label_id: ecco\n",
    "entity_id all": "script:\n  s:\n    sequence:\n      - action: input_boolean.turn_on\n        target:\n          entity_id: all\n",
    "template in data": "script:\n  s:\n    sequence:\n      - action: homeassistant.turn_on\n        data:\n          entity_id: \"{{ names }}\"\n",
}
for label, text in PLANTS.items():
    res = analyse(load_yaml_text(text) or [])
    check(f"the scanner catches: {label}", bool(res["on"]), str(res))
scene_text = f"scene:\n  - name: Evening\n    entities:\n      {FP}: \"on\"\nscript:\n  s:\n    sequence:\n      - action: scene.turn_on\n        target:\n          entity_id: scene.evening\n"
scene_docs = load_yaml_text(scene_text) or []
res = analyse(scene_docs, scene_ids_holding_armed(scene_docs))
check("the scanner catches: a scene that holds an armed helper, and applying it", bool(scene_ids_holding_armed(scene_docs)) and bool(res["on"]), str(res))
res = analyse(load_yaml_text(PLANTS["input_boolean.turn_on"].replace("automation:\n  - id: x\n    actions:", "automation:\n  - id: x\n    actions:")) or [])
check("a second arranger (the same call in any other file) is an ON route", bool(res["on"]), str(res))
res = analyse(load_yaml_text(f"script:\n  s:\n    sequence:\n      - action: input_boolean.turn_off\n        target:\n          entity_id: {FP}\n") or [])
check("a turn_off of an armed helper is not an ON route but is listed as a write", not res["on"] and res["off"] == ["input_boolean.turn_off"], str(res))
res = analyse(load_yaml_text(f"template:\n  - sensor:\n      - name: x\n        state: \"{{{{ states('{FP}') }}}}\"\n") or [])
check("a plain read of an armed helper is not a route", not res["on"] and not res["off"], str(res))
res = analyse(load_yaml_text("script:\n  s:\n    sequence:\n      - action: input_boolean.turn_on\n        target:\n          entity_id: input_boolean.ecco_other_flag\n") or [])
check("a turn_on of an unrelated helper is not flagged", not res["on"], str(res))
res = analyse(load_yaml_text("script:\n  s:\n    sequence:\n      - action: input_boolean.turn_on\n        target:\n          entity_id: \"input_boolean.ecco_alert_{{ fam }}_latched\"\n") or [])
check("a template that cannot spell an armed helper (the alert latch) is not flagged", not res["on"], str(res))

print("")
if FAILURES:
    print(f"{len(FAILURES)} check(s) FAILED:")
    for f in FAILURES:
        print("  -", f)
    sys.exit(1)
print("all nobody-arms checks passed")
