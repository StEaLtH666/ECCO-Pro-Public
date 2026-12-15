"""check-sim: does the dongle simulator still follow the firmware of a package source?

The simulator is a PORT: its entity list is generated from the firmware YAML and its behaviour follows firmware/include/*.h (r1 runtime, URM, F4, safe release, small records). Whenever a source changes
those files the port can lag. This module compares the firmware files of a source with the PORT_BASIS.json that ships with the simulator (the sha256 of every file as it was when the port was last made
to agree), and compares the entity set the firmware defines with the bundled entities.json. It does NOT decide what a changed header means for Home Assistant: it names the files, so a person (or
the lane that owns the simulator) reads their diff against the behaviours table (`ecco_dongle_sim.describe`) and updates the port.

    python -m ecco_iso.cli check-sim --src <package source dir holding firmware/> [--out DIR --label L]
    (Windows: iso.py check-sim --src <dir | rev:<repo>@<commit>> [--out DIR --label L])

`build --sim` additionally REGENERATES the entity list of the instance from the source's firmware YAML when the source has one (so a firmware that adds or removes an entity is followed with no manual step).
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

from . import paths

BASIS_FILE = paths.SIM_SRC / "PORT_BASIS.json"
FW_YAML = "firmware/ecco_clock_dongle_stage3_4_free_power.yaml"
FW_INCLUDE_GLOB = "firmware/include/*.h"


def norm_hash(data: bytes) -> str:
    return hashlib.sha256(data.replace(b"\r\n", b"\n")).hexdigest()


def firmware_files(src: Path) -> dict[str, str]:
    """relative path -> sha256 (line endings normalised) of the firmware YAML and every header of a source."""
    out: dict[str, str] = {}
    y = src / FW_YAML
    if y.is_file():
        out[FW_YAML] = norm_hash(y.read_bytes())
    for h in sorted((src / "firmware" / "include").glob("*.h")) if (src / "firmware" / "include").is_dir() else []:
        out[f"firmware/include/{h.name}"] = norm_hash(h.read_bytes())
    return out


def load_basis() -> dict:
    return json.loads(BASIS_FILE.read_text(encoding="utf-8")) if BASIS_FILE.is_file() else {}


def compare_files(now: dict[str, str], basis: dict[str, str]) -> dict[str, list[str]]:
    return {
        "same": sorted(k for k in now if basis.get(k) == now[k]),
        "differs": sorted(k for k in now if k in basis and basis[k] != now[k]),
        "new": sorted(k for k in now if k not in basis),
        "missing": sorted(k for k in basis if k not in now),
    }


def entity_diff(src: Path) -> dict:
    """the entity set the source's firmware defines versus the bundled entities.json (nothing is written)."""
    import gen_dongle_entities as g

    fw = src / FW_YAML
    if not fw.is_file():
        return {"checked": False, "why": "the source holds no firmware YAML"}
    _device, _slug, rows = g.build_rows(str(fw))
    new = {r["entity_id"]: r for r in rows}
    old = {r["entity_id"]: r for r in json.loads((paths.SIM_SRC / "entities.json").read_text(encoding="utf-8"))["entities"]}
    changed = sorted(k for k in new if k in old and new[k] != old[k])
    return {"checked": True, "firmware_entities": len(new), "bundled_entities": len(old), "added": sorted(set(new) - set(old)), "removed": sorted(set(old) - set(new)),
            "changed": changed, "changed_detail": {k: {f: [old[k].get(f), new[k].get(f)] for f in set(old[k]) | set(new[k]) if old[k].get(f) != new[k].get(f)} for k in changed[:40]}}


def run(src: Path) -> dict:
    basis = load_basis()
    now = firmware_files(src)
    cmp = compare_files(now, basis.get("files", {}))
    ents = entity_diff(src)
    drift = bool(cmp["differs"] or cmp["new"] or cmp["missing"])
    ent_drift = bool(ents.get("added") or ents.get("removed") or ents.get("changed"))
    return {"basis": {k: basis.get(k) for k in ("commit", "made", "note")}, "files": cmp, "file_count": len(now), "entities": ents,
            "port_basis_current": not drift and not ent_drift if now else None, "firmware_changed_since_basis": drift, "entity_set_changed": ent_drift}


def render(rep: dict, label: str) -> str:
    L = [f"# Simulator check against the firmware of {label} (SIMULATED harness, CODE-DERIVED comparison)", ""]
    b = rep["basis"]
    L.append(f"port basis: commit `{b.get('commit')}`, made {b.get('made')}. {b.get('note') or ''}")
    f = rep["files"]
    L.append(f"firmware files compared: {rep['file_count']}; identical to the basis {len(f['same'])}, DIFFERENT {len(f['differs'])}, new {len(f['new'])}, missing {len(f['missing'])}")
    for k in ("differs", "new", "missing"):
        for n in f[k]:
            L.append(f"- {k.upper()}: `{n}`")
    e = rep["entities"]
    if e.get("checked"):
        L.append(f"entities: the firmware defines {e['firmware_entities']}, the bundled list holds {e['bundled_entities']}; added {len(e['added'])}, removed {len(e['removed'])}, changed {len(e['changed'])} "
                 "(`build --sim` regenerates the instance's list from the firmware, so an entity change is followed automatically)")
        for k in ("added", "removed"):
            for n in e[k][:40]:
                L.append(f"- entity {k}: `{n}`")
        for k, d in list(e.get("changed_detail", {}).items())[:20]:
            L.append(f"- entity changed: `{k}` {d}")
    else:
        L.append(f"entities: not compared ({e.get('why')})")
    L.append("")
    if rep["port_basis_current"]:
        L.append("VERDICT: the simulator's port basis is CURRENT for this source.")
    elif rep["port_basis_current"] is None:
        L.append("VERDICT: not decidable (no firmware in the source).")
    else:
        L.append("VERDICT: the firmware CHANGED since the port basis. The simulator's entity list follows automatically; its BEHAVIOURS (`ecco_dongle_sim.describe`, label CODE-DERIVED from a header) are only as current as "
                 "the basis. Read the diff of the files named above against the behaviours table before treating a simulated result as evidence about this firmware: "
                 "`git diff <basis commit> <this commit> -- firmware/include firmware/*.yaml`.")
    return "\n".join(L) + "\n"
