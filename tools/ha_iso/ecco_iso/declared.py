"""What the packages DECLARE (read from the plain YAML of a package directory), to be compared with what a running instance holds.

declared_entities(dir) -> {entity_id: {"kind": ..., "file": ..., "name": ...}}
Entity ids follow Home Assistant's own naming: helpers and scripts use their key; automations and template / platform entities use
slugify(name). Template entities without a name get no id (they are listed as `unnamed`, because nothing can refer to them).
Pure text processing (PyYAML); the slug function is Home Assistant's when it is importable, otherwise an ASCII equivalent.
"""
from __future__ import annotations

import re
import unicodedata
from pathlib import Path

from . import yamlscan

try:  # pragma: no cover - inside the distribution
    from homeassistant.util import slugify as _ha_slugify
except Exception:  # noqa: BLE001
    _ha_slugify = None

HELPERS = ("input_boolean", "input_number", "input_text", "input_select", "input_datetime", "input_button", "counter", "timer", "schedule")
TEMPLATE_DOMAINS = ("sensor", "binary_sensor", "number", "select", "button", "switch", "light", "image", "cover", "fan", "lock", "vacuum", "weather", "event", "update", "alarm_control_panel")


def slugify(text: str) -> str:
    if _ha_slugify:
        return _ha_slugify(str(text))
    t = unicodedata.normalize("NFKD", str(text)).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", "_", t).strip("_")


def declared_entities(pkg_dir: str | Path) -> tuple[dict, list[dict]]:
    out: dict = {}
    unnamed: list[dict] = []
    for f in sorted(Path(pkg_dir).glob("*.yaml")):
        d = yamlscan.plain_load(f) or {}
        if not isinstance(d, dict):
            continue

        def add(eid, kind, name=None):
            out.setdefault(eid, {"kind": kind, "file": f.name, "name": name})

        for dom in HELPERS:
            for key in (d.get(dom) or {}):
                add(f"{dom}.{key}", dom, key)
        for key in (d.get("script") or {}):
            add(f"script.{key}", "script", key)
        for a in d.get("automation") or []:
            if isinstance(a, dict):
                alias = a.get("alias")
                if alias:
                    add("automation." + slugify(alias), "automation", alias)
                else:
                    unnamed.append({"file": f.name, "kind": "automation", "id": a.get("id")})
        for block in d.get("template") or []:
            if not isinstance(block, dict):
                continue
            for dom in TEMPLATE_DOMAINS:
                for e in block.get(dom) or []:
                    if isinstance(e, dict):
                        nm = e.get("name")
                        if nm:
                            add(f"{dom}.{slugify(nm)}", "template." + dom, nm)
                        else:
                            unnamed.append({"file": f.name, "kind": "template." + dom, "unique_id": e.get("unique_id")})
        for e in d.get("sensor") or []:
            if isinstance(e, dict) and e.get("name"):
                add("sensor." + slugify(e["name"]), "platform." + str(e.get("platform")), e["name"])
    return out, unnamed
