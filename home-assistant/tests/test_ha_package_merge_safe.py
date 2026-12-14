"""Offline suite HA-ISO-01 (release candidate round 2): no Home Assistant package loses content in Home Assistant's package merge.

WHY. Home Assistant does not copy a package into the configuration, it MERGES it (homeassistant.config._recursive_merge, measured on a real 2026.12.2 by the isolated-instance
lane H1, finding HA-ISO-01). The merge recurses only through MAPPINGS and silently drops two things that every plain-YAML model of this repository (PyYAML) still sees:
  1. an EMPTY MAPPING under a mapping (`if not pack_conf: continue`): `selector: {boolean: {}}` arrived as `selector: {}`, Home Assistant refused the script
     ("Only one type can be specified") and `script.ecco_alert_reset`, the owner's reset of the alert latches, was DISABLED at load, while the Geek dashboard button called it;
     `some_helper: {}` under `input_boolean:` would create no helper, `attributes: {}` vanishes;
  2. every LIST met on the way (including the top-level domain lists such as `automation:` and `template:`) goes through `remove_falsy`: an item that is falsy
     (0, false, "", null, {}, []) is DROPPED. (A list item that is itself a mapping is NOT recursed into: `data: {}` inside an action is safe.)

WHAT THIS SUITE PROVES (pure Python, PyYAML only, no Home Assistant, no network):
  [0] the scanner finds each member of the class with its line, and leaves the safe look-alikes alone (synthetic texts)
  [1] the scanner agrees with an independent transcription of the merge (the merge model drops exactly what the scanner predicts)
  [2] EVERY package YAML of home-assistant/packages (and every manifest source deployed to /config/packages) loses nothing in the merge, and no
      `selector` of the merged configuration is empty or names two types
  [3] HA-ISO-01 itself: the alert-reset selector is written `boolean:` with no value, the merged selector has exactly the type `boolean`, and the scan of the SAME
      file with the original `boolean: {}` put back in memory is flagged at that line (the guard would have failed on a0a55b7)

The model is RECALLED from the lane-H1 measurement (ISO_h1 section 4), not imported from Home Assistant; the real merge on a real instance is the pre-install gate (T-013).
Test-only. I/O: reads repo files.
"""
from __future__ import annotations

import pathlib
import re
import sys

import yaml

ROOT = pathlib.Path(__file__).resolve().parents[2]
PKGS = ROOT / "home-assistant" / "packages"
MANIFEST = ROOT / "deployment" / "ha-manifest.yaml"
ALERT_SCRIPTS = PKGS / "ecco_alert_scripts.yaml"

FAILURES: list[str] = []


def check(name: str, ok: bool, detail: str = "") -> None:
    if ok:
        print(f"  PASS  {name}")
    else:
        FAILURES.append(name)
        print(f"  FAIL  {name}" + (f" - {detail}" if detail else ""))


MERGE_TAG = "tag:yaml.org,2002:merge"


class _Loader(yaml.SafeLoader):
    """Home Assistant's loader is PyYAML's: a custom tag (`!secret`, `!include` ...) is read as its text so a package that uses one still parses."""


def _any_tag(loader, suffix, node):
    if isinstance(node, yaml.ScalarNode):
        return "<!" + suffix + ":" + str(loader.construct_scalar(node)) + ">"
    if isinstance(node, yaml.SequenceNode):
        return loader.construct_sequence(node)
    return loader.construct_mapping(node)


_Loader.add_multi_constructor("!", _any_tag)


# ---- (1) the scanner: nodes, with lines ----------------------------------------------------------------------------------------------------------------------------------
def _scalar_value(node):
    """The Python value of a scalar node as the loader reads it; a custom-tagged scalar is a non-empty string."""
    if node.tag.startswith("tag:yaml.org,2002:"):
        try:
            return yaml.constructor.SafeConstructor().construct_object(node, deep=True)
        except Exception:  # an unreadable scalar is not provably falsy
            return node.value or "<scalar>"
    return node.value or "<tagged>"


def _key_of(node):
    return _scalar_value(node) if isinstance(node, yaml.ScalarNode) else repr(node.value)


def _pairs(node):
    """The (key node, value node) pairs of a mapping node with YAML merge keys (`<<`) flattened as the loader does (explicit keys win)."""
    own, merged = [], []
    for k, v in node.value:
        if k.tag == MERGE_TAG:
            for src in (v.value if isinstance(v, yaml.SequenceNode) else [v]):
                if isinstance(src, yaml.MappingNode):
                    merged.extend(_pairs(src))
        else:
            own.append((k, v))
    seen = {_key_of(k) for k, _ in own}
    return own + [(k, v) for k, v in merged if _key_of(k) not in seen]


def scan_text(text: str) -> list[dict]:
    """Every place where the package merge drops something: kind EMPTY_MAPPING (path, line) and FALSY_LIST_ITEM (path of the item, line, value).

    A node is `via_maps` while every ancestor (the document root included) is a mapping: that is where the merge recurses. A mapping at depth 1 is a domain (`input_boolean: {}`):
    the merge keeps it as an empty mapping, nothing of it is lost, so only depth 2 and deeper count."""
    root = yaml.compose(text, Loader=_Loader)
    out: list[dict] = []

    def walk(node, path, via_maps):
        if isinstance(node, yaml.MappingNode):
            pairs = _pairs(node)
            if via_maps and not pairs and len(path) >= 2:
                out.append({"kind": "EMPTY_MAPPING", "path": tuple(path), "line": node.start_mark.line + 1})
            for k, v in pairs:
                walk(v, path + [_key_of(k)], via_maps)
        elif isinstance(node, yaml.SequenceNode):
            for i, item in enumerate(node.value):
                falsy, shown = False, None
                if isinstance(item, yaml.ScalarNode):
                    shown = _scalar_value(item)
                    falsy = not shown
                elif isinstance(item, yaml.MappingNode):
                    falsy, shown = not _pairs(item), {}
                elif isinstance(item, yaml.SequenceNode):
                    falsy, shown = not item.value, []
                if via_maps and falsy:
                    out.append({"kind": "FALSY_LIST_ITEM", "path": tuple(path) + (i,), "line": item.start_mark.line + 1, "value": shown})
                walk(item, path + [i], False)    # the merge does not recurse into list items

    if root is not None:
        walk(root, [], True)
    uniq, seen = [], set()
    for f in out:                                  # an alias reached through two paths is two losses; the same path twice (an anchor walked again) is one
        k = (f["kind"], f["path"], f["line"])
        if k not in seen:
            seen.add(k)
            uniq.append(f)
    return uniq


def aggregate(findings: list[dict]) -> tuple[frozenset, dict]:
    """(paths of dropped empty mappings, {list path: number of dropped items}) from the scanner's findings."""
    maps = frozenset(f["path"] for f in findings if f["kind"] == "EMPTY_MAPPING")
    lists: dict = {}
    for f in findings:
        if f["kind"] == "FALSY_LIST_ITEM":
            lists[f["path"][:-1]] = lists.get(f["path"][:-1], 0) + 1
    return maps, lists


# ---- (2) the merge model: an independent transcription of what the lane-H1 measurement describes -----------------------------------------------------------------------------
def _remove_falsy(items):
    return [x for x in items if x]


def _ensure_list(value):
    return [] if value is None else value if isinstance(value, list) else [value]


def _recursive_merge(conf: dict, package: dict):
    duplicate = None
    for key, pack_conf in package.items():
        if isinstance(pack_conf, dict):
            if not pack_conf:
                continue                                           # the empty mapping is skipped
            conf[key] = conf.get(key, {})
            duplicate = _recursive_merge(conf[key], pack_conf)
        elif isinstance(pack_conf, list):
            conf[key] = _remove_falsy(_ensure_list(conf.get(key)) + _ensure_list(pack_conf))
        else:
            if conf.get(key) is not None:
                return key
            conf[key] = pack_conf
    return duplicate


def merge_into(config: dict, doc) -> list[str]:
    """Merge one package document into `config` the way merge_packages_config does; returns the duplicate scalar keys it met."""
    dups = []
    if not isinstance(doc, dict):
        raise ValueError(f"a package must be a mapping at its top level, got {type(doc).__name__}")
    for domain, comp in doc.items():
        if isinstance(comp, list):
            config[domain] = _remove_falsy(_ensure_list(config.get(domain)) + comp)
            continue
        if comp is None:
            comp = {}
        if not isinstance(comp, dict):
            raise ValueError(f"domain {domain!r} must hold a mapping or a list, got {type(comp).__name__}")
        if config.get(domain) is None:
            config[domain] = {}
        dup = _recursive_merge(config[domain], comp)
        if dup is not None:
            dups.append(f"{domain}.{dup}")
    return dups


def model_losses(doc) -> tuple[frozenset, dict]:
    """What the merge model dropped from ONE package merged into an empty configuration, in the scanner's aggregate form."""
    merged: dict = {}
    merge_into(merged, doc)
    maps: set = set()
    lists: dict = {}

    def diff(orig, got, path):
        for k, v in orig.items():
            p = path + (k,)
            if isinstance(v, dict):
                if not v:
                    if len(p) >= 2 and k not in got:
                        maps.add(p)
                else:
                    diff(v, got[k], p)
            elif isinstance(v, list):
                dropped = len(v) - len(got[k])
                if dropped:
                    lists[p] = dropped

    diff(doc, merged, ())
    return frozenset(maps), lists


def load_data(text: str):
    return yaml.load(text, Loader=_Loader)


def scan_and_model(text: str):
    found = scan_text(text)
    return found, aggregate(found), model_losses(load_data(text))


# ---- [0] the scanner on synthetic texts -------------------------------------------------------------------------------------------------------------------------------------
print("[0] the scanner on synthetic packages")
SEL_BAD = "script:\n  s:\n    fields:\n      f:\n        selector:\n          boolean: {}\n    sequence: []\n"
found, _, _ = scan_and_model(SEL_BAD)
check("[0] a selector whose type is an empty mapping is found, with its path and its line",
      len(found) == 1 and found[0]["kind"] == "EMPTY_MAPPING" and found[0]["path"] == ("script", "s", "fields", "f", "selector", "boolean") and found[0]["line"] == 6, repr(found))
found, _, _ = scan_and_model(SEL_BAD.replace("boolean: {}", "boolean:"))
check("[0] the same selector written `boolean:` with no value is NOT a loss", found == [], repr(found))
found, _, _ = scan_and_model("input_boolean:\n  keep:\n  other: {}\n  named:\n    name: x\n")
check("[0] a helper written `{}` is found, one written with no value or with a name is not",
      [f["path"] for f in found] == [("input_boolean", "other")], repr(found))
found, _, _ = scan_and_model("sensor:\n  - name: a\n    attributes: {}\n")
check("[0] an empty mapping inside a list item is NOT touched by the merge (the merge does not recurse into list items)", found == [], repr(found))
found, _, _ = scan_and_model("script:\n  s:\n    sequence:\n      - action: a.b\n        data: {}\n      - {}\n      - 0\n      - action: c.d\n")
check("[0] falsy items of a list reached through mappings are found (an empty mapping and a zero), an action with `data: {}` is not",
      [(f["kind"], f["path"][-1], f["line"]) for f in found] == [("FALSY_LIST_ITEM", 1, 6), ("FALSY_LIST_ITEM", 2, 7)], repr(found))
found, _, _ = scan_and_model("automation:\n  - alias: a\n  - {}\n  - alias: b\n")
check("[0] a falsy item of a top-level domain list (automation, template) is found", [f["path"] for f in found] == [("automation", 1)], repr(found))
found, _, _ = scan_and_model("input_select:\n  m:\n    options: [on, off, x]\n")
check("[0] an unquoted `off` in a list is the boolean false and is found (quote it)", [f["path"] for f in found] == [("input_select", "m", "options", 1)], repr(found))
found, _, _ = scan_and_model("input_select:\n  m:\n    options: ['on', 'off', x]\n    other: []\n")
check("[0] a quoted `off` and an empty list as a value are safe", found == [], repr(found))
found, _, _ = scan_and_model("input_boolean: {}\nautomation: []\n")
check("[0] an empty mapping or list as a whole domain is safe (the merge keeps it empty, nothing of it is lost)", found == [], repr(found))
found, _, _ = scan_and_model("x:\n  matrix:\n    - [1, 0]\n    - k: [0, {}]\n")
check("[0] falsy values inside a list item are not touched (the merge does not recurse into list items), while an empty item of the list itself is",
      found == [] and [f["path"] for f in scan_and_model("x:\n  matrix:\n    - [1, 0]\n    - []\n")[0]] == [("x", "matrix", 1)], repr(found))
found, _, _ = scan_and_model("script:\n  s:\n    a: &e {}\n    b: *e\n    c: {k: &v {z: 1}}\n    d: {<<: *v, w: 2}\n    f: {<<: *e}\n")
check("[0] aliases and merge keys: an alias of an empty mapping is a loss at each path, an effectively empty merge result too, a merge with content is safe",
      sorted(f["path"][-1] for f in found) == ["a", "b", "f"], repr(found))
found, _, _ = scan_and_model("script:\n  s:\n    key: !secret some_key\n    sequence:\n      - action: a.b\n")
check("[0] a package that uses `!secret` still parses and loses nothing", found == [], repr(found))

# ---- [1] the scanner and the merge model agree --------------------------------------------------------------------------------------------------------------------------------
print("[1] the scanner and the independent merge model agree")
SAMPLES = {
    "selector": SEL_BAD,
    "helpers": "input_boolean:\n  keep:\n  other: {}\n  named:\n    name: x\ninput_text:\n  t: {}\n",
    "falsy list": "script:\n  s:\n    sequence:\n      - action: a.b\n      - {}\n      - 0\n      - ''\n      - null\n      - []\n",
    "domain list": "automation:\n  - alias: a\n  - {}\ntemplate:\n  - {}\n  - sensor: [{name: z}]\n",
    "aliases": "script:\n  s:\n    a: &e {}\n    b: *e\n    seq: &l [0, {k: 1}]\n    seq2: *l\n",
    "clean": "script:\n  s:\n    selector:\n      boolean:\n    sequence:\n      - action: a.b\n        data: {}\n",
}
for name, text in SAMPLES.items():
    found, scanned, modelled = scan_and_model(text)
    check(f"[1] sample {name!r}: the scanner's prediction equals what the merge model drops", scanned == modelled, f"scanner {scanned} model {modelled}")
check("[1] the samples with a defect are all non-empty on both sides and the clean sample is empty on both",
      all(scan_and_model(t)[1] != (frozenset(), {}) for k, t in SAMPLES.items() if k != "clean") and scan_and_model(SAMPLES["clean"])[1] == (frozenset(), {}))
try:
    merge_into({}, ["not", "a", "mapping"])
    check("[1] a package whose top level is not a mapping is refused by the model", False)
except ValueError:
    check("[1] a package whose top level is not a mapping is refused by the model", True)

# ---- [2] every package -------------------------------------------------------------------------------------------------------------------------------------------------------------
print("[2] every home-assistant package")
files = sorted(PKGS.glob("*.yaml"))
manifest = yaml.safe_load(MANIFEST.read_text(encoding="utf-8"))
deployed = sorted({e["source"] for e in manifest["home_assistant_packages"] if str(e["destination"]).startswith("/config/packages/")})
scan_set = sorted({p.relative_to(ROOT).as_posix() for p in files} | set(deployed))
check("[2] the scan covers the whole packages folder (at least 40 package files) and every manifest source that is deployed to /config/packages",
      len(files) >= 40 and len(deployed) >= 40 and set(deployed) <= set(scan_set), f"{len(files)} files, {len(deployed)} deployed")
check("[2] every package named by the manifest exists", all((ROOT / rel).is_file() for rel in deployed), repr([r for r in deployed if not (ROOT / r).is_file()]))
merged_all: dict = {}
all_clean = True
for rel in scan_set:
    text = (ROOT / rel).read_text(encoding="utf-8")
    try:
        found, scanned, modelled = scan_and_model(text)
        doc = load_data(text)
        merge_into(merged_all, doc)
    except Exception as exc:  # a package that does not even parse is a failure of its own
        check(f"[2] {rel} parses and merges in the model", False, f"{type(exc).__name__}: {exc}")
        all_clean = False
        continue
    where = "; ".join(f"line {f['line']} {f['kind']} {'.'.join(map(str, f['path']))}" for f in found)
    check(f"[2] {rel}: nothing is dropped by the package merge", not found, where)
    check(f"[2] {rel}: the scanner and the merge model agree", scanned == modelled, f"scanner {scanned} model {modelled}")
    all_clean = all_clean and not found
check("[2] all packages together: no package loses content in the merge", all_clean)


def selectors(node, path=()):
    if isinstance(node, dict):
        for k, v in node.items():
            if k == "selector" and isinstance(v, dict):
                yield path + (k,), v
            yield from selectors(v, path + (k,))
    elif isinstance(node, list):
        for i, v in enumerate(node):
            yield from selectors(v, path + (i,))


# the symptom Home Assistant reported: a selector must name exactly one type ("Only one type can be specified")
bad_selectors = [(".".join(map(str, p)), sorted(v)) for p, v in selectors(merged_all.get("script", {})) if len(v) != 1]
check("[2] every selector of every merged script names exactly one type", not bad_selectors, repr(bad_selectors))
check("[2] the merged configuration holds at least the scripts and helpers of the packages (the model merged something)",
      len(merged_all.get("script", {})) >= 30 and len(merged_all.get("input_boolean", {})) >= 10, f"{len(merged_all.get('script', {}))} scripts, {len(merged_all.get('input_boolean', {}))} input_boolean")

# ---- [3] HA-ISO-01 itself -----------------------------------------------------------------------------------------------------------------------------------------------------------
print("[3] HA-ISO-01: script.ecco_alert_reset")
alert_text = ALERT_SCRIPTS.read_text(encoding="utf-8")
sel = merged_all.get("script", {}).get("ecco_alert_reset", {}).get("fields", {}).get("verified_at_display", {}).get("selector")
check("[3] script.ecco_alert_reset survives the merge with its field selector naming exactly the type boolean", isinstance(sel, dict) and list(sel) == ["boolean"], repr(sel))
check("[3] the selector is written `boolean:` with no value (no `{}` anywhere in the selector block)",
      re.search(r"^ {8}selector:\n {10}boolean:\n {4}sequence:", alert_text, re.M) is not None and "boolean: {}" not in alert_text)
original = alert_text.replace("selector:\n          boolean:\n", "selector:\n          boolean: {}\n", 1)
before = scan_text(original)
bline = next((i for i, ln in enumerate(original.splitlines(), 1) if ln.strip() == "boolean: {}"), None)
check("[3] the original defect is detected: the same file with `boolean: {}` put back is flagged at exactly that line and nowhere else",
      original != alert_text and bline is not None and [(f["kind"], f["line"], f["path"][-4:]) for f in before] == [("EMPTY_MAPPING", bline, ("fields", "verified_at_display", "selector", "boolean"))], repr(before))
check("[3] the merge model agrees that the original would have dropped it",
      model_losses(load_data(original))[0] == frozenset({tuple(before[0]["path"])}) if before else False)

if FAILURES:
    print(f"\n{len(FAILURES)} check(s) FAILED")
    sys.exit(1)
print("\nall checks passed")
