"""Entity availability inventory: every entity id the dashboards and the frontend cards refer to, against a running isolated instance.

Sources scanned (text, regex): <src>/home-assistant/dashboards/*.yaml and <src>/frontend/*/{src,examples}/**  (tests, dist, node_modules,
preview and mocks are NOT requirements and are skipped). Each reference becomes one of
  PRESENT            in the state machine now
  PRESENT_VIA_SLUG   a bare dongle entity name that a card prefixes with the device slug at run time (dump_to_grid_active ->
                     ecco_clock_dongle_dump_to_grid_active) and that exists with the prefix
  REGISTRY_ONLY      in the entity registry but with no state (disabled by default, or its integration is not running)
  DYNAMIC            a prefix built at render time ('sensor.x_timezone' ~ n ~ '_time'): matched against what exists
  ABSENT_ECCO        an ecco_* entity (package helper, template, dongle) that does not exist after load: a DEFECT or a missing simulator entity
  ABSENT_EXTERNAL    an entity of an integration the isolated instance does not run (weather, solcast, person, sun, ...): needs a stub
Evidence class: SIMULATED (a real Home Assistant engine, a simulated dongle).
"""
from __future__ import annotations

import json
import re
from collections import defaultdict
from pathlib import Path

from .client import Ha

DOMAINS = ("sensor", "binary_sensor", "number", "select", "switch", "button", "text", "input_boolean", "input_number", "input_text",
           "input_select", "input_datetime", "input_button", "script", "automation", "timer", "counter", "weather", "person", "sun", "zone",
           "light", "climate", "update", "event", "calendar", "todo", "device_tracker", "group", "scene", "schedule")
ID_RE = re.compile(r"(?<![A-Za-z0-9_.])((?:%s)\.[a-z0-9_]+)(?=(?P<tail>[^\n]{0,12}))" % "|".join(DOMAINS))      # the tail is a LOOKAHEAD: two ids a few characters apart ("<br>") must both be found
DYN_TAIL = re.compile(r"^['\"`]\s*[~+]|^\$\{|^\{\{|^\s*\+\s*['\"`]|^['\"]\s*\+|^\['")
SKIP_PARTS = ("node_modules", "/dist/", "/test/", "/tests/", "/preview/", "/mock", "\\dist\\", "\\test\\", "\\preview\\", "__pycache__")


def _scan_file(p: Path, refs: dict, kind: str) -> None:
    try:
        text = p.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return
    for ln, line in enumerate(text.splitlines(), 1):
        for m in ID_RE.finditer(line):
            eid, tail = m.group(1), m.group("tail")
            if p.suffix in (".ts", ".js") and (m.start() == 0 or line[m.start() - 1] not in "'\"`"):
                continue   # in card code an entity id is a string literal; `schedule.armed`, `button.on` and `text.split` are not entities
            dyn = bool(DYN_TAIL.match(tail)) or eid.endswith("_")
            key = eid.rstrip("_") if dyn else eid
            e = refs[(key, dyn)]
            e["files"].add(f"{kind}:{p.name}")
            if len(e["lines"]) < 3:
                e["lines"].append(f"{p.name}:{ln}")


def collect_refs(src: Path) -> dict:
    refs: dict = defaultdict(lambda: {"files": set(), "lines": []})
    dd = src / "home-assistant" / "dashboards"
    for p in sorted(dd.glob("*.yaml")):
        _scan_file(p, refs, "dashboard")
    fe = src / "frontend"
    if fe.is_dir():
        for card in sorted(fe.iterdir()):
            for sub in ("src", "examples"):
                d = card / sub
                if not d.is_dir():
                    continue
                for p in sorted(d.rglob("*")):
                    s = str(p).replace("\\", "/")
                    if p.is_file() and p.suffix in (".ts", ".js", ".yaml", ".json") and not any(x in s for x in SKIP_PARTS):
                        _scan_file(p, refs, "card:" + card.name)
    return refs


def classify(refs: dict, states: set, registry: set) -> dict:
    out = {"PRESENT": [], "PRESENT_VIA_SLUG": [], "REGISTRY_ONLY": [], "DYNAMIC": [], "ABSENT_ECCO": [], "ABSENT_EXTERNAL": []}
    allids = states | registry
    for (eid, dyn), info in sorted(refs.items()):
        rec = {"id": eid, "files": sorted(info["files"]), "lines": info["lines"]}
        if dyn:
            m = sorted(x for x in allids if x.startswith(eid))
            rec["matches"] = len(m)
            rec["examples"] = m[:3]
            out["DYNAMIC"].append(rec)
        elif eid in states:
            out["PRESENT"].append(rec)
        elif eid in registry:
            out["REGISTRY_ONLY"].append(rec)
        elif (lambda d, o: f"{d}.ecco_clock_dongle_{o}" in allids)(*eid.split(".", 1)):
            out["PRESENT_VIA_SLUG"].append(rec)
        elif ".ecco_" in eid or eid.split(".", 1)[1].startswith("ecco"):
            out["ABSENT_ECCO"].append(rec)
        else:
            out["ABSENT_EXTERNAL"].append(rec)
    return out


def run(a) -> str:
    from . import paths

    cfg = paths.config_dir(a.lane, a.name)
    port = json.loads((paths.run_dir(a.lane, a.name) / "manifest.json").read_text())["port"]
    ha = Ha(cfg, port)
    states = {s["entity_id"] for s in ha.states()}
    registry = {r["entity_id"] for r in ha.entity_registry()}
    refs = collect_refs(Path(a.src))
    res = classify(refs, states, registry)
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    summary = {k: len(v) for k, v in res.items()}
    (out / f"INVENTORY_{a.label}.json").write_text(json.dumps({"summary": summary, "src": str(a.src), "states": len(states), "registry": len(registry), **res},
                                                              indent=1), encoding="utf-8")
    md = [f"# Entity availability inventory: {a.label} (SIMULATED)", "", f"summary: {summary}; state machine {len(states)}, registry {len(registry)}", ""]
    for k in ("ABSENT_ECCO", "ABSENT_EXTERNAL", "REGISTRY_ONLY", "DYNAMIC"):
        md.append(f"## {k} ({len(res[k])})")
        md.append("")
        for r in res[k][:200]:
            md.append(f"- `{r['id']}`" + (f" ({r['matches']} match)" if "matches" in r else "") + f" in {', '.join(r['lines'][:3])}")
        md.append("")
    (out / f"INVENTORY_{a.label}.md").write_text("\n".join(md), encoding="utf-8")
    return json.dumps(summary)
