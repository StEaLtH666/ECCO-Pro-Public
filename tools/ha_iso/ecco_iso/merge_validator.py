"""THE PACKAGE-MERGE VALIDATOR: load every package the way Home Assistant does and flag every place where plain YAML differs from the
merged result (empty mappings, falsy list items, duplicates across packages, loader differences, anchors).

Runs inside the ecco-l3 distribution with the shared venv (it imports Home Assistant). Read-only on the config directory it is given:
the real `homeassistant.config.merge_packages_config` runs inside Home Assistant's own check-config machinery (`scripts.check_config`),
wrapped to record the configuration before and after the merge. The result is compared with an IDEAL merge (the same packages merged
without any drop) so that everything the real merge lost is named with the package file, the path and the line.

Evidence class of every finding: SIMULATED-ENGINE (a real Home Assistant 2026.12.x merge on the isolated instance's own config copy).
"""
from __future__ import annotations

import copy
import json
import logging
import sys
from pathlib import Path

import yaml

from . import yamlscan


def plainify(x):
    if isinstance(x, dict):
        return {str(k) if not isinstance(k, (int, float, bool)) else k: plainify(v) for k, v in x.items()}
    if isinstance(x, (list, tuple)):
        return [plainify(v) for v in x]
    if isinstance(x, str):
        return str(x)
    return x


def ideal_merge(pre: dict, packages: dict) -> tuple[dict, list[dict]]:
    """The merge as an author expects it: mappings merge, lists concatenate, nothing is dropped. Scalar conflicts are listed (first wins)."""
    out = copy.deepcopy(pre)
    conflicts: list[dict] = []

    def merge(dst: dict, key, val, pname: str, path: str):
        if isinstance(val, dict):
            cur = dst.get(key)
            if cur is None:
                cur = dst[key] = {}
            if not isinstance(cur, dict):
                conflicts.append({"package": pname, "path": path, "why": "mapping meets non-mapping"})
                return
            for k2, v2 in val.items():
                merge(cur, k2, v2, pname, path + "." + str(k2))
        elif isinstance(val, list):
            cur = dst.get(key)
            if not cur:  # None, or the empty mapping Home Assistant's config loader substitutes for a bare `automation:`
                dst[key] = list(val)
            elif isinstance(cur, list):
                dst[key] = cur + list(val)
            else:
                dst[key] = [cur] + list(val)
        else:
            if dst.get(key) is not None:
                conflicts.append({"package": pname, "path": path, "why": "scalar defined twice", "kept": repr(dst.get(key))[:60],
                                  "ignored": repr(val)[:60]})
            else:
                dst[key] = val

    for pname, pconf in packages.items():
        if not isinstance(pconf, dict):
            continue
        for comp, cconf in pconf.items():
            if comp == "homeassistant":
                continue
            if cconf is None:
                out.setdefault(comp, {})
                continue
            merge(out, comp, cconf, pname, str(comp))
    return out, conflicts


def duplicate_identities(packages: dict) -> list[dict]:
    """The same automation alias/id, template unique_id or script key defined by two package files (Home Assistant logs or silently merges)."""
    seen: dict[tuple, list[str]] = {}

    def note(kind, key, pname):
        if key:
            seen.setdefault((kind, str(key)), []).append(pname)

    for pname, p in packages.items():
        if not isinstance(p, dict):
            continue
        for a in p.get("automation") or []:
            if isinstance(a, dict):
                note("automation.alias", a.get("alias"), pname)
                note("automation.id", a.get("id"), pname)
        for blk in p.get("template") or []:
            if isinstance(blk, dict):
                for dom, items in blk.items():
                    if isinstance(items, list):
                        for e in items:
                            if isinstance(e, dict):
                                note("template.unique_id", e.get("unique_id"), pname)
        for dom in ("script", "input_boolean", "input_number", "input_text", "input_select", "input_datetime", "timer", "counter"):
            for k in (p.get(dom) or {}):
                note(dom + ".key", k, pname)
    return [{"kind": k[0], "key": k[1], "packages": v} for k, v in sorted(seen.items()) if len(v) > 1]


def _canon(v) -> str:
    return json.dumps(v, sort_keys=True, default=str)


def diff_lost(ideal, real, path: str = "") -> list[dict]:
    """Things present in the ideal merge but absent from the real one (mappings by key, lists as multisets)."""
    out: list[dict] = []
    if isinstance(ideal, dict) and isinstance(real, dict):
        for k, v in ideal.items():
            p = f"{path}.{k}" if path else str(k)
            if k not in real:
                out.append({"path": p, "lost": v if not isinstance(v, (dict, list)) or len(_canon(v)) < 200 else "<%s>" % type(v).__name__})
            else:
                out += diff_lost(v, real[k], p)
    elif isinstance(ideal, list) and isinstance(real, list):
        have: dict[str, int] = {}
        for r in real:
            have[_canon(r)] = have.get(_canon(r), 0) + 1
        for i, it in enumerate(ideal):
            c = _canon(it)
            if have.get(c, 0) > 0:
                have[c] -= 1
            else:
                out.append({"path": f"{path}[{i}]", "lost": it if len(c) < 200 else "<list item>", "in_list": True})
    elif ideal != real:
        out.append({"path": path, "changed": {"ideal": ideal if len(_canon(ideal)) < 120 else "<long>",
                                              "real": real if len(_canon(real)) < 120 else "<long>"}})
    return out


def loader_diff(path: Path, config_dir: Path) -> list[dict]:
    """Plain PyYAML versus Home Assistant's own YAML loader on one file (types and values, secrets resolved identically)."""
    from homeassistant.util.yaml import Secrets, loader as hl

    ha = plainify(hl.load_yaml(str(path), Secrets(config_dir)))
    secrets = plainify(hl.load_yaml(str(config_dir / "secrets.yaml"))) if (config_dir / "secrets.yaml").exists() else {}

    def resolve(x):
        if isinstance(x, dict):
            return {k: resolve(v) for k, v in x.items()}
        if isinstance(x, list):
            return [resolve(v) for v in x]
        if isinstance(x, str) and x.startswith("<!secret:") and x.endswith(">"):
            return secrets.get(x[9:-1], x)
        return x

    plain = resolve(yamlscan.plain_load(path))
    return diff_pair(plain, ha, "")


def diff_pair(a, b, path: str) -> list[dict]:
    out: list[dict] = []
    if type(a) is not type(b) and not (isinstance(a, (int, float)) and isinstance(b, (int, float)) and not isinstance(a, bool) and not isinstance(b, bool)):
        out.append({"path": path, "plain": repr(a)[:80], "ha": repr(b)[:80], "why": f"type {type(a).__name__} vs {type(b).__name__}"})
    elif isinstance(a, dict):
        for k in a.keys() | b.keys():
            p = f"{path}.{k}" if path else str(k)
            if k not in b:
                out.append({"path": p, "why": "only in plain YAML"})
            elif k not in a:
                out.append({"path": p, "why": "only in the Home Assistant loader"})
            else:
                out += diff_pair(a[k], b[k], p)
    elif isinstance(a, list):
        if len(a) != len(b):
            out.append({"path": path, "why": f"list length {len(a)} vs {len(b)}"})
        for i, (x, y) in enumerate(zip(a, b)):
            out += diff_pair(x, y, f"{path}[{i}]")
    elif a != b:
        out.append({"path": path, "plain": repr(a)[:80], "ha": repr(b)[:80], "why": "value"})
    return out


def key_lines(text: str) -> dict:
    """path tuple -> line number of every mapping key of a YAML text (for pointing a finding at its place in the file)."""
    root = yaml.compose(text, Loader=yamlscan._L)
    idx: dict = {}

    def walk(node, path):
        if isinstance(node, yaml.MappingNode):
            for k, v in node.value:
                kv = yamlscan._scalar_value(k) if isinstance(k, yaml.ScalarNode) else repr(k)
                idx[tuple(path + [kv])] = k.start_mark.line + 1
                walk(v, path + [kv])
        elif isinstance(node, yaml.SequenceNode):
            for i, v in enumerate(node.value):
                idx[tuple(path + [i])] = v.start_mark.line + 1
                walk(v, path + [i])

    if root is not None:
        walk(root, [])
    return idx


def _locate(path: str, pkg_texts: dict[str, str]) -> list[dict]:
    """Which package file (and line) holds the dotted path (list indexes as [n] are cut: the list as a whole is located)."""
    parts = [p for p in path.replace("[", ".[").split(".") if p]
    keys: list = []
    for p in parts:
        if p.startswith("["):
            keys.append(int(p[1:-1]))
        else:
            keys.append(p)
    hits = []
    for fn, txt in pkg_texts.items():
        idx = key_lines(txt)
        k = tuple(keys)
        while k and k not in idx:
            k = k[:-1]
        if len(k) == len(keys):
            hits.append({"file": fn, "line": idx[k]})
    return hits


def make_scratch(cfg: Path, scratch: Path) -> None:
    """A private copy of the parts of an instance's config that check-config reads (never check a running instance's own directory)."""
    import shutil

    if scratch.exists():
        shutil.rmtree(scratch)
    scratch.mkdir(parents=True)
    for f in ("configuration.yaml", "secrets.yaml"):
        if (cfg / f).exists():
            shutil.copyfile(cfg / f, scratch / f)
    shutil.copytree(cfg / "packages", scratch / "packages")
    if (cfg / "ecco").is_dir():
        shutil.copytree(cfg / "ecco", scratch / "ecco")
    if (cfg / "custom_components").is_dir():
        shutil.copytree(cfg / "custom_components", scratch / "custom_components", ignore=shutil.ignore_patterns("__pycache__"))


def run(config_dir: str | Path, extra_files: list[str] | None = None) -> dict:
    from homeassistant.helpers import check_config as hcc
    from homeassistant.scripts import check_config as cc

    config_dir = Path(config_dir)
    cap: dict = {}
    orig = hcc.merge_packages_config

    async def wrapper(hass, config, packages, _log_pkg_error=None):
        cap["pre"] = plainify(copy.deepcopy(dict(config)))
        cap["packages"] = plainify(copy.deepcopy(dict(packages)))
        errs: list[dict] = []
        cap["pkg_errors"] = errs

        def log(hass_, pack, comp, cfg, msg):
            errs.append({"package": pack, "component": comp, "message": str(msg)[:400]})
            return _log_pkg_error(hass_, pack, comp, cfg, msg) if _log_pkg_error else None

        res = await orig(hass, config, packages, log)
        cap["post"] = plainify(copy.deepcopy(dict(config)))
        return res

    hcc.merge_packages_config = wrapper
    logging.disable(logging.CRITICAL)
    try:
        res = cc.check(str(config_dir), secrets=True)
    finally:
        hcc.merge_packages_config = orig
        logging.disable(logging.NOTSET)

    def msgs(d):
        out = {}
        for dom, items in d.items():
            out[str(dom)] = [str(i)[:400] for i in items if isinstance(i, str)]
        return out

    pkg_files = sorted((config_dir / "packages").glob("*.yaml"))
    pkg_texts = {f.name: f.read_text(encoding="utf-8") for f in pkg_files}
    report: dict = {
        "ha_version": __import__("homeassistant.const", fromlist=["__version__"]).__version__,
        "packages": [f.name for f in pkg_files],
        "check_errors": msgs(res.get("except", {})),
        "check_warnings": msgs(res.get("warn", {})),
        "pkg_errors": cap.get("pkg_errors", []),
    }
    # static prediction
    static: dict = {}
    for f in pkg_files:
        p = yamlscan.predict_losses(f)
        static[f.name] = {"dropped": p["dropped"], "duplicate_keys": p["duplicate_keys"], "merge_keys": p["merge_keys"],
                          "anchors": len(p["anchors"]), "aliases": len(p["aliases"]), "harmless_empty": len(p["harmless_empty"])}
    report["static"] = static
    # dynamic: the real merge versus the ideal merge
    if "post" in cap:
        ideal, conflicts = ideal_merge(cap["pre"], cap["packages"])
        lost = diff_lost(ideal, cap["post"])
        for item in lost:
            item["where"] = _locate(item["path"], pkg_texts)
        report["dynamic_lost"] = lost
        report["ideal_conflicts"] = conflicts
        report["duplicate_identities"] = duplicate_identities(cap["packages"])
        predicted = {(fn, d["path"]) for fn, s in static.items() for d in s["dropped"]}
        found = set()
        for item in lost:
            for w in item.get("where", []):
                found.add((w["file"], item["path"]))
        report["cross_check"] = {
            "dynamic_loss_count": len(lost),
            "static_predicted_count": sum(len(s["dropped"]) for s in static.values()),
            "note": "static paths are file-relative, dynamic paths are config-relative; compare counts and the named lines by eye",
        }
    # loader differences: packages and (optionally) dashboards and other yaml
    ld: dict = {}
    for f in pkg_files:
        try:
            d = loader_diff(f, config_dir)
        except Exception as e:  # noqa: BLE001
            d = [{"path": "", "why": f"loader raised {type(e).__name__}: {str(e)[:200]}"}]
        if d:
            ld[f.name] = d
    for ef in extra_files or []:
        p = Path(ef)
        try:
            d = loader_diff(p, config_dir)
        except Exception as e:  # noqa: BLE001
            d = [{"path": "", "why": f"loader raised {type(e).__name__}: {str(e)[:200]}"}]
        if d:
            ld[p.name] = d
    report["loader_diff"] = ld
    # structure of the other files (dashboards): anchors, merge keys, duplicate keys, empty mappings
    others: dict = {}
    for ef in extra_files or []:
        p = Path(ef)
        s = yamlscan.scan_text(p.read_text(encoding="utf-8"))
        others[p.name] = {"duplicate_keys": s["duplicate_keys"], "merge_keys": s["merge_keys"], "anchors": len(s["anchors"]),
                          "aliases": len(s["aliases"]), "empty_mappings": [i for i in s["items"] if i["kind"] == "EMPTY_MAPPING"][:20]}
    report["other_files"] = others
    return report


if __name__ == "__main__":  # pragma: no cover
    out = run(sys.argv[1], sys.argv[2:])
    print(json.dumps(out, indent=1, default=str)[:20000])
