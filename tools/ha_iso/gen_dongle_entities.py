"""Generate ecco_dongle_sim/entities.json from the firmware YAML (the ESPHome definition IS the entity contract of the real dongle).

usage (inside the distribution, shared venv):  python gen_dongle_entities.py <firmware.yaml> <out.json> [referenced_ids.txt]

One record per entity the real firmware EXPOSES to Home Assistant (internal: true entities do not exist in HA and are skipped; entities
the firmware declares `disabled_by_default: true` are kept with disabled=true so the registry entry is created disabled, as ESPHome does).
Entity ids follow the real naming: <domain>.<slug(device friendly name + " " + entity name)> with the repository slug ecco_clock_dongle.
CODE-DERIVED: names, units, device and state classes, options, number ranges come straight from the firmware text; nothing is invented
except `default` (a neutral starting value, overridden by the scenario table).
"""
from __future__ import annotations

import json
import re
import sys

import yaml

PLATFORM_DOMAIN = {"sensor": "sensor", "text_sensor": "sensor", "binary_sensor": "binary_sensor", "number": "number", "switch": "switch",
                   "select": "select", "button": "button", "text": "text"}


class _L(yaml.SafeLoader):
    pass


def _any(loader, suffix, node):
    if isinstance(node, yaml.ScalarNode):
        return "<!" + suffix + ":" + str(loader.construct_scalar(node)) + ">"
    if isinstance(node, yaml.SequenceNode):
        return loader.construct_sequence(node)
    return loader.construct_mapping(node)


_L.add_multi_constructor("!", _any)


def slugify(text: str) -> str:
    try:
        from homeassistant.util import slugify as s

        return s(text)
    except Exception:  # noqa: BLE001
        t = re.sub(r"[^a-z0-9]+", "_", text.lower()).strip("_")
        return t


def build_rows(fw: str) -> tuple[str, str, list]:
    """(device friendly name, device slug, entity records sorted by id) of a firmware YAML: no file is written."""
    d = yaml.load(open(fw, encoding="utf-8"), Loader=_L)
    subs = {k: str(v) for k, v in (d.get("substitutions") or {}).items()}

    def sub(s):
        if not isinstance(s, str):
            return s
        for k, v in subs.items():
            s = s.replace("${" + k + "}", v)
        return s

    device = d["esphome"].get("friendly_name") or d["esphome"]["name"]
    prefix_slug = slugify(device)  # ecco_clock_dongle
    rows = []
    seen = set()
    def expand(plat):
        """Entries with their own name, plus the named sub-entities of component platforms such as `platform: debug` (reset_reason: {name: ...})."""
        for e in d.get(plat) or []:
            if not isinstance(e, dict):
                continue
            if e.get("name"):
                yield e
            else:
                for k, v in e.items():
                    if isinstance(v, dict) and v.get("name"):
                        yield {**v, "platform": e.get("platform"), "id": v.get("id") or f"{e.get('platform')}_{k}"}

    for plat, dom in PLATFORM_DOMAIN.items():
        for e in expand(plat):
            if not e.get("name"):
                continue
            if e.get("internal") is True:
                continue
            name = sub(e["name"])
            eid = f"{dom}.{slugify(device + ' ' + name)}"
            if eid in seen:
                continue
            seen.add(eid)
            r = {"entity_id": eid, "key": eid.split(".", 1)[1][len(prefix_slug) + 1:], "domain": dom, "fw_platform": plat, "name": name,
                 "fw_id": e.get("id"), "fw_type": e.get("platform")}
            for src, dst in (("unit_of_measurement", "unit"), ("device_class", "device_class"), ("state_class", "state_class"),
                             ("entity_category", "entity_category"), ("icon", "icon"), ("accuracy_decimals", "accuracy")):
                if e.get(src) is not None:
                    r[dst] = sub(e[src])
            if e.get("disabled_by_default"):
                r["disabled"] = True
            if plat == "select":
                r["options"] = [sub(o) for o in e.get("options", [])]
                r["default"] = sub(e.get("initial_option")) if e.get("initial_option") else (r["options"][0] if r["options"] else None)
            if plat == "number":
                r["min"], r["max"], r["step"] = (float(sub(e.get(k))) if re.fullmatch(r"-?\d+(\.\d+)?", str(sub(e.get(k)))) else None
                                                   for k in ("min_value", "max_value", "step"))
                r["mode"] = e.get("mode", "auto")
                iv = sub(e.get("initial_value"))
                r["default"] = float(iv) if iv is not None and re.fullmatch(r"-?\d+(\.\d+)?", str(iv)) else (r["min"] if r["min"] is not None else 0.0)
            if plat == "switch":
                r["default"] = "on" if str(e.get("restore_mode", "")).upper().endswith("ON") else "off"
            if plat == "binary_sensor":
                r["default"] = "off"
            if plat == "sensor":
                r["default"] = 0
            if plat == "text_sensor":
                r["default"] = ""
            rows.append(r)
    rows.sort(key=lambda r: r["entity_id"])
    return device, prefix_slug, rows


def main(fw: str, out: str, refs: str | None) -> int:
    device, prefix_slug, rows = build_rows(fw)
    json.dump({"device_name": device, "slug": prefix_slug, "entities": rows}, open(out, "w", encoding="utf-8", newline="\n"), indent=0,
              sort_keys=True)
    by = {}
    for r in rows:
        by[r["domain"]] = by.get(r["domain"], 0) + 1
    print("entities", len(rows), by)
    if refs:
        want = {ln.strip() for ln in open(refs, encoding="utf-8") if ln.strip()}
        have = {r["entity_id"] for r in rows}
        missing = sorted(want - have)
        print("referenced", len(want), "missing from the firmware", len(missing))
        for m in missing:
            print("  MISSING", m)
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1], sys.argv[2], sys.argv[3] if len(sys.argv) > 3 else None))
