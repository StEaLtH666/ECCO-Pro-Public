#!/usr/bin/env python3
"""Replay the intent layer (intelligence/intent.py, contract ids HA-120..HA-124, test T-020) over RECORDED snapshots of the entity states.

Read-only: it reads one JSON-lines file (or standard input), runs the pure reference `intent.compute_entities` on every snapshot at
the snapshot's own time, and prints a per-local-day report. No network, no clock, nothing written, no entity touched.

    python intelligence/tools/intent_replay.py snapshots.jsonl [--tz Europe/London] [--json] [--strip-maskcat]
    <producer> | python intelligence/tools/intent_replay.py - --strip-maskcat

INPUT. One JSON object per line. Two shapes are accepted:
  * the acceptance sampler's tick: {"t_utc_start": "<ISO, offset>", "states": {entity_id: {"state": ..., "attrs": {...}}}}
  * the plain form:                 {"t": "<ISO, offset>", "views": {entity_id: {"state": ..., "attributes": {...}}}}
Only the entities the intent layer reads (intent.READS) are taken from a snapshot; every other key is dropped on reading, so nothing else
reaches the report. A snapshot with no usable time is counted and skipped.

A FILE THAT MAY HOLD THE SITE'S PRIVATE DEVICE PREFIX is read through the project's mask helper, never directly: produce the lines with
the helper and pass them on standard input with --strip-maskcat (the helper puts "N: " before every line; this flag removes it).

WHAT IT REPORTS, per local day and for the whole run: the number of snapshots, the intent status counts (VALID / STALE / BLOCKED /
NO_ADVICE / STARTING), the basis counts, the lowest and highest target shown, the number of times the shown target changed, how many
snapshots had a Dump window, a latest finish, and a PV dampening factor, and the share of snapshots in which the target was numeric
(`valid_share`). Inputs the recording does not hold (the plan's export hold, the effective reserve, the window end, the aim buffer, the
Dump-proven helper) are read as unavailable, which the intent layer handles fail-closed; `inputs_missing` says which were never seen.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from collections import Counter, OrderedDict
from datetime import datetime, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from intelligence import intent  # noqa: E402

REPORT_SCHEMA = "ecco-intel-intent-replay/1"
_MASK_PREFIX = re.compile(r"^\d+: ?")


def _time(x) -> datetime | None:
    if not isinstance(x, str):
        return None
    try:
        d = datetime.fromisoformat(x.replace("Z", "+00:00"))
    except ValueError:
        return None
    return d if d.tzinfo is not None and d.utcoffset() is not None else None


def snapshot_views(obj) -> tuple[datetime | None, dict]:
    """(time, views restricted to the entities the intent layer reads) from one snapshot object of either accepted shape."""
    if not isinstance(obj, dict):
        return None, {}
    t = _time(obj.get("t_utc_start", obj.get("t")))
    src = obj.get("states") if isinstance(obj.get("states"), dict) else obj.get("views")
    views: dict = {}
    if isinstance(src, dict):
        for eid in intent.READS:
            v = src.get(eid)
            if isinstance(v, dict):
                a = v.get("attrs", v.get("attributes"))
                views[eid] = {"state": v.get("state"), "attributes": a if isinstance(a, dict) else {}}
    return t, views


def replay(snapshots, *, tz: str = "Europe/London") -> dict:
    """The report over an iterable of snapshot objects. Pure; never raises for any content of a snapshot."""
    zone = ZoneInfo(tz)
    days: "OrderedDict[str, dict]" = OrderedDict()
    seen_inputs: set[str] = set()
    skipped = total = 0
    prev_target: dict[str, float | None] = {}
    timed = []
    for obj in snapshots:
        t, views = snapshot_views(obj)
        if t is None:
            skipped += 1
        else:
            timed.append((t, views))
    timed.sort(key=lambda p: p[0])          # a recording may arrive out of order; the days and the change count follow time
    for t, views in timed:
        total += 1
        seen_inputs.update(views)
        out = intent.compute_entities(views, t.timestamp())
        day = t.astimezone(zone).date().isoformat()
        d = days.setdefault(day, {"snapshots": 0, "status": Counter(), "basis": Counter(), "target_min": None, "target_max": None,
                                  "target_changes": 0, "with_dump_window": 0, "with_finish": 0, "with_pv_factor": 0, "valid": 0})
        d["snapshots"] += 1
        st = out[intent.OUT["status"]]["state"]
        d["status"][st] += 1
        tgt = out[intent.OUT["target"]]["state"]
        attrs = out[intent.OUT["target"]]["attributes"]
        if tgt is not None:
            d["valid"] += 1
            d["basis"][attrs["basis"]] += 1
            d["target_min"] = tgt if d["target_min"] is None else min(d["target_min"], tgt)
            d["target_max"] = tgt if d["target_max"] is None else max(d["target_max"], tgt)
        if day in prev_target and prev_target[day] is not None and tgt is not None and tgt != prev_target[day]:
            d["target_changes"] += 1
        if tgt is not None:
            prev_target[day] = tgt
        if out[intent.OUT["dump"]]["state"] not in (None, "NONE"):
            d["with_dump_window"] += 1
        if out[intent.OUT["finish"]]["state"] is not None:
            d["with_finish"] += 1
        if out[intent.OUT["pv"]]["state"] is not None:
            d["with_pv_factor"] += 1
    rows = []
    for day, d in days.items():
        rows.append({"day": day, "snapshots": d["snapshots"], "status": dict(sorted(d["status"].items())),
                     "basis": dict(sorted(d["basis"].items())), "target_min": d["target_min"], "target_max": d["target_max"],
                     "target_changes": d["target_changes"], "with_dump_window": d["with_dump_window"], "with_finish": d["with_finish"],
                     "with_pv_factor": d["with_pv_factor"], "valid_share": round(d["valid"] / d["snapshots"], 3)})
    total_valid = sum(r["valid_share"] * r["snapshots"] for r in rows)
    return {"schema": REPORT_SCHEMA, "intent_version": intent.INTENT_VERSION, "read_only": True, "tz": tz, "snapshots": total,
            "skipped_without_time": skipped, "days": rows,
            "valid_share": None if not total else round(total_valid / total, 3),
            "inputs_missing": [e for e in intent.READS if e not in seen_inputs],
            "status_total": dict(sorted(sum((Counter(r["status"]) for r in rows), Counter()).items()))}


def render_text(rep: dict) -> str:
    lines = [f"Intent replay: {rep['snapshots']} snapshots over {len(rep['days'])} local days ({rep['tz']}); valid share {rep['valid_share']}; "
             f"skipped without a time {rep['skipped_without_time']}", f"  inputs never seen in the recording: {', '.join(rep['inputs_missing']) or 'none'}"]
    for r in rep["days"]:
        lines.append(f"  {r['day']}: n={r['snapshots']} valid={r['valid_share']} status={r['status']} target {r['target_min']}..{r['target_max']} "
                     f"changes={r['target_changes']} dump={r['with_dump_window']} finish={r['with_finish']} pv={r['with_pv_factor']}")
    return "\n".join(lines)


def _lines(path: str, strip: bool):
    fh = sys.stdin if path == "-" else open(path, encoding="utf-8")
    try:
        for ln in fh:
            ln = ln.rstrip("\r\n")
            if strip:
                ln = _MASK_PREFIX.sub("", ln, count=1)
            if ln.strip():
                yield ln
    finally:
        if fh is not sys.stdin:
            fh.close()


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Replay the intent layer over recorded entity-state snapshots (read-only)")
    ap.add_argument("snapshots", help="JSON-lines file, or - for standard input")
    ap.add_argument("--tz", default="Europe/London")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--strip-maskcat", action="store_true", help="remove the 'N: ' the mask helper puts before every line")
    a = ap.parse_args(argv)
    try:
        objs = []
        for ln in _lines(a.snapshots, a.strip_maskcat):
            try:
                objs.append(json.loads(ln))
            except ValueError:
                objs.append(None)
        rep = replay(objs, tz=a.tz)
    except (OSError, ValueError, KeyError) as exc:
        print(f"error: {type(exc).__name__}", file=sys.stderr)
        return 2
    print(json.dumps(rep, indent=1, sort_keys=True) if a.json else render_text(rep))
    return 0


if __name__ == "__main__":
    sys.exit(main())
