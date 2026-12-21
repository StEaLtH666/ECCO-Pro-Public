#!/usr/bin/env python3
"""Read a generated dashboard file of a worktree and write its views as JSON for the render rig (read-only on the worktree).

    python -I -B -X utf8 extract_views.py <worktree> <dashboard.yaml> <out.json>

The rig itself is Node and has no YAML parser (no package may be added), so this one step turns `home-assistant/dashboards/<file>`
into plain JSON: {"dashboard": name, "top": {non-view keys}, "views": [{title, path, max_columns, sections: [{column_span, cards}]}]}.
Entity ids stay in the repository placeholder form. Standard library and PyYAML only. No network.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import yaml


def extract(worktree: Path, name: str) -> dict:
    src = worktree / "home-assistant" / "dashboards" / name
    doc = yaml.safe_load(src.read_text(encoding="utf-8"))
    views = []
    for v in doc.get("views", []):
        views.append({
            "title": v.get("title"), "path": v.get("path"), "type": v.get("type"), "max_columns": v.get("max_columns", 4),
            "sections": [{"column_span": s.get("column_span", 1), "row_span": s.get("row_span", 1), "cards": s.get("cards", [])} for s in v.get("sections", [])],
        })
    top = {k: v for k, v in doc.items() if k != "views"}
    return {"dashboard": name, "top": top, "views": views}


def main(argv: list[str]) -> int:
    if len(argv) != 4:
        print(__doc__)
        return 2
    out = extract(Path(argv[1]), argv[2])
    Path(argv[3]).write_text(json.dumps(out, indent=1, ensure_ascii=True), encoding="ascii", newline="\n")
    print(f"{argv[2]}: {len(out['views'])} views -> {argv[3]}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
