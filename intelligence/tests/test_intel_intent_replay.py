#!/usr/bin/env python3
"""The intent replay tool (intelligence/tools/intent_replay.py, contract test T-020): the reference intent layer run over recorded
entity-state snapshots, here a SYNTHETIC week (fictional year 2030) in both accepted shapes.

  [1] reading: both snapshot shapes, only the entities the intent layer reads are kept, hostile snapshots
  [2] the replay: a recorded week with a stale hour, a blocked night, a power-cut override, a Saving Session, a reserve clamp; every figure
      recomputed independently from the snapshots
  [3] per-day grouping in the site's zone (including the change of clocks), the target-change count, the share, the missing inputs
  [4] the command line: file and standard input, the mask helper's line-number prefix, the exit codes, JSON output, bad input
  [5] nothing leaks and nothing is written (static, and an end-to-end check that no other key of a snapshot reaches the report)
"""

from __future__ import annotations

import ast
import io
import json
import subprocess
import sys
from contextlib import redirect_stdout
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "intelligence" / "tools"))

import intent_replay as ir  # noqa: E402
from intelligence import intent  # noqa: E402

FAILURES: list[str] = []


def check(name: str, condition: bool, detail: str = "") -> None:
    if condition:
        print(f"  PASS  {name}")
    else:
        FAILURES.append(name)
        print(f"  FAIL  {name}" + (f" - {detail}" if detail else ""))


UTC = timezone.utc
D0 = datetime(2030, 1, 15, 0, 0, tzinfo=UTC)


def iso(t: datetime) -> str:
    return t.isoformat()


def views_at(t: datetime, *, charge="82", sys_status="OK", reserve="40", held="", item_status="OK", window_end_h=5.5, age_s=120.0,
             event=True, last_good_age_s=None) -> dict:
    gen = t - timedelta(seconds=age_s)
    ok = {"generated_at": iso(gen), "valid_until": iso(gen + timedelta(seconds=900)), "status": item_status}
    v = {
        intent.IN_STATUS: {"state": sys_status, "attributes": {"generated_at": iso(gen), "valid_until": iso(gen + timedelta(seconds=900))}},
        intent.IN_CHARGE: {"state": charge, "attributes": {**ok, "advice": {"binding_constraint": "DEMAND", "target_soc_pct": float(charge) if charge.replace('.', '').isdigit() else None,
                                                                          "effective_reserve_pct": 40, "window": [iso(t - timedelta(hours=1)), iso(t + timedelta(hours=window_end_h))]}}},
        intent.IN_PV: {"state": "14.2", "attributes": {**ok, "advice": {"ratio": 0.62, "source": "forecast_a", "n_pairs": 7, "label": "MEDIUM"}}},
        intent.IN_HOLD: {"state": "held" if held else "clear", "attributes": {"held_by": held}},
        intent.IN_RESERVE: {"state": reserve, "attributes": {}},
        intent.IN_WINDOW_END: {"state": iso(t + timedelta(hours=window_end_h)), "attributes": {}},
        intent.IN_AIM_BUFFER: {"state": "60", "attributes": {}},
        intent.IN_DUMP_PROVEN: {"state": "3000", "attributes": {}},
    }
    if event:
        v[intent.IN_EVENT] = {"state": "2.4", "attributes": {**ok, "advice": {"event": {"start": iso(t + timedelta(hours=2)), "end": iso(t + timedelta(hours=3))},
                                                                              "export_advised": True, "export_kwh": 2.4, "export_kw_avg": 2.4}}}
    if last_good_age_s is not None:
        v[intent.IN_STATUS]["attributes"]["last_good"] = {"generated_at": iso(t - timedelta(seconds=last_good_age_s)), "values": {"charge_target": 70}}
    return v


def tick(t: datetime, v: dict) -> dict:
    """The acceptance sampler's shape, with extra entities and keys that must not reach the report."""
    st = {eid: {"entity_id": eid, "state": s["state"], "attrs": s["attributes"], "read_at": iso(t)} for eid, s in v.items()}
    st["sensor.unrelated_site_thing"] = {"entity_id": "sensor.unrelated_site_thing", "state": "SECRET-123", "attrs": {"token": "abc"}}
    return {"schema": "ecco-intel-acceptance-sample/1", "mode": "tick", "t_utc_start": iso(t), "site_ids_given": {"x": 1}, "states": st}


def plain(t: datetime, v: dict) -> dict:
    return {"t": iso(t), "views": v}


# ---------------------------------------------------------------- [1] reading
print("[1] reading")
t0 = D0 + timedelta(hours=12)
v0 = views_at(t0)
tt, vv = ir.snapshot_views(tick(t0, v0))
check("the sampler's tick: the time and exactly the entities the intent layer reads", tt == t0 and set(vv) == set(intent.READS) - set() and "sensor.unrelated_site_thing" not in vv,
      str(sorted(set(vv) ^ set(intent.READS))))
check("attrs becomes attributes", vv[intent.IN_CHARGE]["attributes"]["status"] == "OK")
tp, vp = ir.snapshot_views(plain(t0, v0))
check("the plain shape gives the same views", tp == t0 and vp == vv)
for bad in (None, 5, "x", [], {}, {"t": "yesterday", "views": {}}, {"t": "2030-01-01T00:00:00", "views": {}}, {"t_utc_start": 5}):
    t, v = ir.snapshot_views(bad)
    check(f"a snapshot with no usable time ({str(bad)[:30]}) has no time", t is None)
check("a snapshot whose states are not a mapping has no views", ir.snapshot_views({"t": iso(t0), "views": 5})[1] == {})
check("an entity that is not a mapping is dropped", intent.IN_STATUS not in ir.snapshot_views({"t": iso(t0), "views": {intent.IN_STATUS: "OK"}})[1])
check("attributes that are not a mapping become empty", ir.snapshot_views({"t": iso(t0), "views": {intent.IN_STATUS: {"state": "OK", "attributes": 5}}})[1][intent.IN_STATUS]["attributes"] == {})

# ---------------------------------------------------------------- [2] the replay of a recorded week
print("[2] a recorded week")
snaps, truth = [], []
for day in range(7):
    for hour in range(0, 24, 3):
        t = D0 + timedelta(days=day, hours=hour)
        kw = {}
        if day == 1 and hour == 12:
            kw = dict(sys_status="STALE", charge="unknown", item_status="BLOCKED", last_good_age_s=1200)       # a stale hour with a last good value
        if day == 2:
            kw = dict(sys_status="BLOCKED", charge="unknown", item_status="BLOCKED")                             # a blocked day
        if day == 3 and hour >= 18:
            kw = dict(held="prepare_power_cut", reserve="80")                                                     # the owner's override
        if day == 4:
            kw = dict(charge=str(60 + hour), reserve="40")                                                        # a target that moves through the day
        if day == 5:
            kw = dict(charge="30", reserve="50")                                                                  # a reserve clamp
        if day == 6:
            kw = dict(event=False)
        v = views_at(t, **kw)
        snaps.append(tick(t, v) if (day + hour) % 2 == 0 else plain(t, v))
        truth.append((t, v))
rep = ir.replay(snaps, tz="UTC")
check("every snapshot counted, none skipped", rep["snapshots"] == 56 and rep["skipped_without_time"] == 0 and len(rep["days"]) == 7)
by = {r["day"]: r for r in rep["days"]}
# independent recomputation straight from the reference
exp: dict = {}
for t, v in truth:
    out = intent.compute_entities(v, t.timestamp())
    d = exp.setdefault(t.date().isoformat(), {"status": {}, "targets": [], "dump": 0, "finish": 0, "pv": 0})
    d["status"][out[intent.OUT["status"]]["state"]] = d["status"].get(out[intent.OUT["status"]]["state"], 0) + 1
    if out[intent.OUT["target"]]["state"] is not None:
        d["targets"].append(out[intent.OUT["target"]]["state"])
    d["dump"] += out[intent.OUT["dump"]]["state"] not in (None, "NONE")
    d["finish"] += out[intent.OUT["finish"]]["state"] is not None
    d["pv"] += out[intent.OUT["pv"]]["state"] is not None
ok_all = True
for day, d in exp.items():
    r = by[day]
    same = (r["status"] == dict(sorted(d["status"].items())) and r["target_min"] == (min(d["targets"]) if d["targets"] else None)
            and r["target_max"] == (max(d["targets"]) if d["targets"] else None) and r["with_dump_window"] == d["dump"]
            and r["with_finish"] == d["finish"] and r["with_pv_factor"] == d["pv"] and r["valid_share"] == round(len(d["targets"]) / 8, 3))
    if not same:
        ok_all = False
        print("   mismatch", day, r, d)
check("every day's counts, ranges and shares equal an independent recomputation from the reference", ok_all)
check("a normal day is VALID in every snapshot", by["2030-01-15"]["valid_share"] == 1.0 and by["2030-01-15"]["status"] == {"VALID": 8})
check("a stale slot whose last good value is 20 minutes old shows that value (LAST_GOOD): one of the day's eight is on that basis",
      by["2030-01-16"]["valid_share"] == 1.0 and by["2030-01-16"]["basis"].get("INTELLIGENCE_LAST_GOOD") == 1 and by["2030-01-16"]["target_min"] == 70.0, str(by["2030-01-16"]))
old_lg = intent.compute_entities(views_at(D0 + timedelta(days=1, hours=12), sys_status="STALE", charge="unknown", item_status="BLOCKED", last_good_age_s=3601),
                                 (D0 + timedelta(days=1, hours=12)).timestamp())
check("a last good value one second past the hour is NOT shown (the intent is STALE and carries no number)",
      old_lg[intent.OUT["target"]]["state"] is None and old_lg[intent.OUT["status"]]["state"] == "STALE")
check("a blocked day has no numeric target at all", by["2030-01-17"]["valid_share"] == 0.0 and by["2030-01-17"]["target_min"] is None and by["2030-01-17"]["status"] == {"BLOCKED": 8})
check("Prepare for power cut makes the evening 100 percent (basis counted)", by["2030-01-18"]["target_max"] == 100.0 and by["2030-01-18"]["basis"].get("POWER_CUT_PREPARE") == 2)
check("a target that moves through the day is counted as changes", by["2030-01-19"]["target_changes"] == 7 and by["2030-01-19"]["target_min"] == 60.0 and by["2030-01-19"]["target_max"] == 81.0)
check("a target below the reserve is clamped up to it", by["2030-01-20"]["target_min"] == 50.0 and by["2030-01-20"]["target_max"] == 50.0)
check("a day without a Saving Session has no Dump window", by["2030-01-21"]["with_dump_window"] == 0 and by["2030-01-15"]["with_dump_window"] > 0)
check("the whole-run share and the status totals add up", rep["snapshots"] == sum(rep["status_total"].values()) and 0.0 < rep["valid_share"] < 1.0)
check("the run's inputs: all nine were seen in this recording", rep["inputs_missing"] == [])
sub = ir.replay([tick(t0, {k: v for k, v in v0.items() if k in (intent.IN_STATUS, intent.IN_CHARGE)})], tz="UTC")
check("inputs the recording lacks are named, and the intent layer handles them fail-closed (a numeric target without a reserve clamp)",
      set(sub["inputs_missing"]) == set(intent.READS) - {intent.IN_STATUS, intent.IN_CHARGE} and sub["days"][0]["valid_share"] == 1.0 and sub["days"][0]["with_finish"] == 0)
check("an empty recording is an empty report, not an error", ir.replay([])["snapshots"] == 0 and ir.replay([])["valid_share"] is None and ir.replay([])["days"] == [])
check("hostile snapshots never raise", ir.replay([None, 5, "x", {"t": iso(t0), "views": {intent.IN_STATUS: {"state": ["x"], "attributes": {"last_good": 5}}}}], tz="UTC")["snapshots"] == 1)

# ---------------------------------------------------------------- [3] days in the site zone
print("[3] days in the site zone")
# 2030-03-31 00:30 UTC is 00:30 London (clocks still GMT); 2030-03-31 23:30 UTC is 00:30 on 1 April London (BST)
a, b = datetime(2030, 3, 31, 23, 30, tzinfo=UTC), datetime(2030, 3, 31, 22, 30, tzinfo=UTC)
rz = ir.replay([plain(a, views_at(a)), plain(b, views_at(b))], tz="Europe/London")
check("the local day is the site's: 23:30 UTC on the day the clocks go forward is already the next local day", [r["day"] for r in rz["days"]] == ["2030-03-31", "2030-04-01"])
ru = ir.replay([plain(a, views_at(a)), plain(b, views_at(b))], tz="UTC")
check("in UTC both are the same day", [r["day"] for r in ru["days"]] == ["2030-03-31"] and ru["days"][0]["snapshots"] == 2)
check("the change count is per local day and never crosses a day", rz["days"][0]["target_changes"] == 0 and rz["days"][1]["target_changes"] == 0)

# ---------------------------------------------------------------- [4] the command line
print("[4] the command line")
TOOL = ROOT / "intelligence" / "tools" / "intent_replay.py"
lines = [json.dumps(s) for s in snaps[:8]]
text = "\n".join(lines) + "\n"
p = subprocess.run([sys.executable, "-I", "-B", "-X", "utf8", str(TOOL), "-", "--tz", "UTC"], input=text.encode(), capture_output=True)
check("standard input: exit 0 and a text report", p.returncode == 0 and b"Intent replay: 8 snapshots" in p.stdout, (p.stderr or p.stdout)[:200].decode(errors="replace"))
masked = "\n".join(f"{i + 1}: {ln}" for i, ln in enumerate(lines)) + "\n"
p2 = subprocess.run([sys.executable, "-I", "-B", "-X", "utf8", str(TOOL), "-", "--strip-maskcat", "--tz", "UTC"], input=masked.encode(), capture_output=True)
check("with --strip-maskcat the helper's 'N: ' prefix is removed and the result is identical", p2.returncode == 0 and p2.stdout == p.stdout)
p3 = subprocess.run([sys.executable, "-I", "-B", "-X", "utf8", str(TOOL), "-", "--tz", "UTC"], input=masked.encode(), capture_output=True)
check("without it a prefixed line is not JSON: the line is counted as skipped, not a crash", p3.returncode == 0 and b"skipped without a time 8" in p3.stdout)
p4 = subprocess.run([sys.executable, "-I", "-B", "-X", "utf8", str(TOOL), "-", "--json", "--tz", "UTC"], input=text.encode(), capture_output=True)
js = json.loads(p4.stdout)
check("--json prints the report", p4.returncode == 0 and js["schema"] == ir.REPORT_SCHEMA and js["snapshots"] == 8 and js["read_only"] is True)
p5 = subprocess.run([sys.executable, "-I", "-B", "-X", "utf8", str(TOOL), str(ROOT / "no_such_file.jsonl")], capture_output=True)
check("a missing file is exit 2 and a class name only", p5.returncode == 2 and p5.stdout == b"" and b"error: FileNotFoundError" in p5.stderr)
buf = io.StringIO()
with redirect_stdout(buf):
    rc_in = ir.main([str(ROOT / "no_such_file.jsonl")])
check("main() returns the exit code in-process too", rc_in == 2 and buf.getvalue() == "")

# ---------------------------------------------------------------- [5] nothing leaks, nothing is written
print("[5] nothing leaks and nothing is written")
whole = json.dumps(rep) + p.stdout.decode() + p4.stdout.decode()
check("no key of a snapshot other than the intent inputs reaches the report", "SECRET-123" not in whole and "token" not in whole and "unrelated" not in whole)
check("the report carries only dates, counts, ranges and constant words", all(k in ("schema", "intent_version", "read_only", "tz", "snapshots", "skipped_without_time", "days", "valid_share",
                                                                             "inputs_missing", "status_total") for k in rep))
text_src = TOOL.read_text(encoding="utf-8")
mods = [(n.names[0].name if isinstance(n, ast.Import) else (n.module or "")).split(".")[0] for n in ast.walk(ast.parse(text_src)) if isinstance(n, (ast.Import, ast.ImportFrom))]
check("the tool imports no network, process or database module", not set(mods) & {"socket", "http", "urllib", "subprocess", "sqlite3", "requests", "homeassistant", "shutil", "os"}, str(mods))
check("it opens files for reading only", all(not (isinstance(n, ast.Call) and getattr(n.func, "id", "") == "open" and any(isinstance(a, ast.Constant) and isinstance(a.value, str) and set(a.value) & set("wax+") for a in n.args))
                                             for n in ast.walk(ast.parse(text_src))) and "write_text" not in text_src and "write_bytes" not in text_src)
low = text_src.lower()
check("it carries no control vocabulary and reads no clock", not any(w in low for w in ("write_register", "modbus", "call_service", "mqtt", "api/services", "esphome.", "datetime.now", "time.time", "utcnow")))
check("the tool is plain ASCII", all(ord(ch) < 128 for ch in text_src))

print("")
if FAILURES:
    print(f"{len(FAILURES)} check(s) FAILED in the intent replay suite:")
    for f_ in FAILURES:
        print("  -", f_)
    sys.exit(1)
print("all intent replay checks passed")
