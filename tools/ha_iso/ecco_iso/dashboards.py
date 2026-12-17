"""Read the hosted dashboards back through Home Assistant's own websocket API (lovelace/dashboards/list, lovelace/config, lovelace/resources) and
summarise them: views, cards, custom card types and the entity ids they name. This is the HOSTING proof (Home Assistant parsed the YAML dashboard and serves it);
rendering is a browser job (lane H2 / UI). Evidence class: SIMULATED engine, REAL dashboard files.
"""
from __future__ import annotations

import json
import re

from .client import Ha

ENT_RE = re.compile(r"\b((?:sensor|binary_sensor|number|select|switch|button|input_\w+|script|automation|timer|weather|sun|event|scene)\.[a-z0-9_]+)\b")


def _walk(node, out: dict) -> None:
    if isinstance(node, dict):
        t = node.get("type")
        if isinstance(t, str):
            out["card_types"][t] = out["card_types"].get(t, 0) + 1
        for v in node.values():
            _walk(v, out)
    elif isinstance(node, list):
        for v in node:
            _walk(v, out)
    elif isinstance(node, str):
        for m in ENT_RE.findall(node):
            out["entities"].add(m)


def readback(ha: Ha) -> dict:
    lst = ha.ws({"type": "lovelace/dashboards/list"}).get("result", [])
    states = {s["entity_id"] for s in ha.states()}
    res = {"dashboards": [], "resources": None}
    try:
        res["resources"] = [r.get("url") for r in ha.ws({"type": "lovelace/resources"}).get("result", [])]
    except Exception as e:  # noqa: BLE001
        res["resources"] = f"error {type(e).__name__}"
    for d in lst:
        url = d.get("url_path")
        row = {"url_path": url, "title": d.get("title"), "mode": d.get("mode"), "require_admin": d.get("require_admin")}
        try:
            r = ha.ws({"type": "lovelace/config", "url_path": url, "force": True})
            if not r.get("success"):
                row["error"] = (r.get("error") or {}).get("message", "refused")
            else:
                cfg = r["result"]
                acc = {"card_types": {}, "entities": set()}
                _walk(cfg, acc)
                views = cfg.get("views", []) if isinstance(cfg, dict) else []
                row.update(views=len(views), view_titles=[v.get("title") or v.get("path") for v in views], card_types=dict(sorted(acc["card_types"].items(), key=lambda x: -x[1])[:25]),
                           entities_named=len(acc["entities"]), entities_missing=sorted(e for e in acc["entities"] if e not in states)[:40],
                           entities_missing_count=sum(1 for e in acc["entities"] if e not in states), config_bytes=len(json.dumps(cfg)))
        except Exception as e:  # noqa: BLE001
            row["error"] = f"{type(e).__name__}: {str(e)[:120]}"
        res["dashboards"].append(row)
    return res
