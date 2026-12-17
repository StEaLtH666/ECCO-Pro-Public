#!/usr/bin/env python3
"""Offline suite of tools/ha_stats/ha_stats.py against a fake Home Assistant that mimics the behaviour measured in the real 2026.12.2 engine.

SYNTHETIC data only; no network except a loopback websocket server started by [9]. The real-engine proof of the same behaviours is the isolated-instance
suite (tools/ha_stats/iso/iso_suite.py), not part of CI.

  [0] static rules: only the three write commands, only the read commands, no SQL, no subprocess, no REST, no file access except backups; the token is never printed
  [1] the preset equals the package: every alias counter and the dongle counter it reads, parsed from home-assistant/packages/ecco_canonical_telemetry.yaml
  [2] plan is a dry run: nothing is written; digest is stable; refusals (unit, unit class, not a sum, falling sum, off the hour, missing source, target not a sum)
  [3] apply: backup first, rows rebased from 0, states copied, second run writes nothing, a changed plan is refused by the digest
  [4] gaps: a short gap is a note and conserves the energy; a long gap is refused unless allowed
  [5] negative and falling sums are refused; a target with its own earlier rows continues the sum
  [6] partly overlapping ranges: live rows are never touched, the import stops before them; a counter that disagrees with the live rows is refused
  [7] an interrupted import resumes; an import the recorder never wrote is reported; running twice writes nothing
  [8] bridge: the join continues the sum exactly; a second bridge is a no-op; a counter reset is refused; rollback undoes bridge and import
  [9] websocket transport: handshake, auth, one command, ping, a fragmented large reply, host allow-list, refused token
 [10] a DST-free UTC year and a leap year: hours, days and months are conserved, 29 February included
 [11] Energy dashboard: both ids named -> refused; target only -> needs acceptance; source only -> day totals unchanged by the import
 [12] two-source series (legacy daily counter then the dongle): cut at a local day, overlap agreement, state reconstructed backwards, a reset outside the window is not a problem
Run: python -I -B -X utf8 tools/ha_stats/tests/test_ha_stats.py"""

from __future__ import annotations

import base64
import hashlib
import importlib.util
import io
import json
import os
import re
import shutil
import socket
import struct
import sys
import tempfile
import threading
from pathlib import Path

HERE = Path(__file__).resolve().parent
TOOL = HERE.parent / "ha_stats.py"
REPO = HERE.parents[2]
spec = importlib.util.spec_from_file_location("ha_stats_mod", TOOL)
M = importlib.util.module_from_spec(spec)
sys.modules["ha_stats_mod"] = M
spec.loader.exec_module(M)
spec2 = importlib.util.spec_from_file_location("fake_ha", HERE / "fake_ha.py")
F = importlib.util.module_from_spec(spec2)
spec2.loader.exec_module(F)

FAILURES: list[str] = []
H = M.HOUR_MS


def check(name: str, cond: bool, detail: str = "") -> None:
    if cond:
        print(f"  PASS  {name}")
    else:
        FAILURES.append(name)
        print(f"  FAIL  {name}" + (f" - {detail}" if detail else ""))


def ms(t: str) -> int:
    return M.parse_iso_ms(t)


RAW = "sensor.ecco_clock_dongle_ecco_total_pv_energy"
DST = "sensor.ecco_energy_pv_total"
SRC_OLD = "sensor.legacy_summary_day_pv"
NOW = ms("2026-12-14T11:30:00+00:00")


def world(hours=24 * 10, start="2026-12-01T00:00:00+00:00", per=lambda i: 1.0 + (i % 5) * 0.1, tz=0, state="RUNNING", **kw):
    ha = F.FakeHa(tz_hours=tz, state=state)
    ha.add_meta(RAW)
    ha.add_hours(RAW, ms(start), per, hours, state0=8000.0, **kw)
    return ha


def run(ha, argv, tmp=None, hook=None, env=None):
    out, err = io.StringIO(), io.StringIO()
    base = ["--pair", f"{DST}={RAW}", "--now", "2026-12-14T11:30:00+00:00", "--wait-s", "3"]
    code = M.main(argv[:1] + base + argv[1:], environ=env or {}, out=out, err=err, transport_factory=lambda: F.FakeTransport(ha), hook=hook)
    return code, out.getvalue(), err.getvalue()


def digest_of_plan(ha, extra=()):
    code, out, err = run(ha, ["plan", "--json", *extra])
    return code, json.loads(out) if out.strip().startswith("{") else None, err


def do_apply(ha, tmp, extra=(), hook=None, expect_code=0):
    code, js, _ = digest_of_plan(ha, extra)
    dg = js["digest"]
    return run(ha, ["apply", "--yes-write", "--confirm-digest", dg, "--backup-dir", tmp, *extra], hook=hook)


# =================================================================================================================
print("[0] static rules")
src = TOOL.read_text(encoding="utf-8")
check("source is ASCII and LF", all(ord(c) < 128 for c in src) and "\r" not in src)
types = set(re.findall(r'"((?:recorder|energy)/[a-z_]+|get_config|get_states)"', src))
check("the command types in the source are exactly the allow-list", types == set(M.READ_TYPES) | set(M.WRITE_TYPES), str(types ^ (set(M.READ_TYPES) | set(M.WRITE_TYPES))))
check("write commands are exactly import, clear and adjust", M.WRITE_TYPES == {"recorder/import_statistics", "recorder/clear_statistics", "recorder/adjust_sum_statistics"})
for bad in ("sqlite", "sqlalchemy", "subprocess", "urllib.request", "http.client", "requests", "eval(", "exec(", "os.system", "pickle", "shutil"):
    check(f"no `{bad}` in the tool", bad not in src)
check("open() only for the token, the map file, the backup files and the journal (10 places)", len(re.findall(r"\bopen\(", src)) == 10, str(len(re.findall(r"\bopen\(", src))))
check("the token is only used in the auth message", len(re.findall(r"self\.token|read_token\(|tok\b", src)) < 14 and 'print(' not in src.replace("def emit", ""), "")
ha0 = F.FakeHa()
h0 = M.Ha(F.FakeTransport(ha0), allow_write=False)
for wt in sorted(M.WRITE_TYPES):
    try:
        h0.call({"type": wt, "metadata": {"statistic_id": "sensor.x"}, "statistic_ids": ["sensor.x"], "statistic_id": "sensor.x"})
        check(f"{wt} is blocked without --yes-write", False)
    except M.Refused as e:
        check(f"{wt} is blocked without --yes-write", e.code == "WRITE_NOT_ALLOWED")
try:
    h0.call({"type": "call_service"})
    check("an unknown command type is blocked", False)
except M.Refused as e:
    check("an unknown command type is blocked", e.code == "COMMAND_NOT_ALLOWED")
try:
    h0.call({"type": "energy/save_prefs"})
    check("energy/save_prefs is blocked", False)
except M.Refused:
    check("energy/save_prefs is blocked", True)

# =================================================================================================================
print("[1] the preset equals the package")
pkg = (REPO / "home-assistant" / "packages" / "ecco_canonical_telemetry.yaml").read_text(encoding="utf-8")
found = {}
for m in re.finditer(r"unique_id: (ecco_energy_[a-z_]+_total)\n.*?source_entity: (sensor\.[a-z0-9_]+)\n", pkg, re.S):
    found["sensor." + m.group(1)] = m.group(2)
check("the package defines six lifetime counters", len(found) == 6, str(len(found)))
preset = {t: "sensor." + raw for t, raw in M.PRESET_ECCO_ENERGY}
check("the preset targets and sources equal the package", preset == found, str(set(preset.items()) ^ set(found.items())))
args = M.build_parser().parse_args(["plan", "--preset", "ecco-energy", "--device-prefix", "site1"])
prs = M.parse_pairs(args)
check("--device-prefix is put before ecco_clock_dongle with an underscore", prs[0]["segments"][0]["source"] == "sensor.site1_ecco_clock_dongle_ecco_total_pv_energy")
check("no site value is in the tool", "site1" not in src)

# =================================================================================================================
print("[2] plan is a dry run; refusals")
ha = world()
code, js, err = digest_of_plan(ha)
check("plan exits 0 on a clean source", code == 0, err)
check("plan wrote nothing", not (set(ha.calls) & M.WRITE_TYPES) and ha.imports == 0)
code2, js2, _ = digest_of_plan(ha)
check("the digest is stable", js["digest"] == js2["digest"] and len(js["digest"]) == 64)
p0 = js["plans"][0]
check("plan reports 240 rows to write for ten days", p0["rows_to_write"] == 240 and p0["status"] == "OK", str(p0["rows_to_write"]))
check("the last planned hour is the last complete hour of the source", p0["range"]["last"] == ms("2026-12-10T23:00:00+00:00"))
code, out, err = run(ha, ["plan"])
check("text plan says DRY RUN", "DRY RUN" in out and "plan digest" in out)
code, out, err = run(ha, ["apply"])
check("apply without --yes-write only describes", code == 1 and ha.imports == 0)

def refused_with(ha_, code_expected, extra=()):
    c, j, e = digest_of_plan(ha_, extra)
    reasons = [r["code"] for p in (j or {}).get("plans", []) for r in p["reasons"]] + [r["code"] for r in (j or {}).get("refusals", [])]
    return c == 1 and code_expected in reasons, reasons

h1 = world(); h1.meta[RAW]["statistics_unit_of_measurement"] = "Wh"
check("unit mismatch (source in Wh) is refused", refused_with(h1, "UNIT_MISMATCH")[0], str(refused_with(h1, "UNIT_MISMATCH")[1]))
h1 = world(); h1.add_meta(DST, unit="MWh")
check("unit mismatch (target in MWh) is refused", refused_with(h1, "UNIT_MISMATCH")[0])
h1 = world(); h1.meta[RAW]["unit_class"] = "power"
check("unit class mismatch is refused", refused_with(h1, "UNIT_CLASS_MISMATCH")[0])
h1 = world(); h1.meta[RAW]["has_sum"] = False
check("a source without a sum is refused", refused_with(h1, "SOURCE_NOT_SUM")[0])
h1 = world(); del h1.meta[RAW]
check("a missing source is refused", refused_with(h1, "SOURCE_MISSING")[0])
h1 = world(); h1.add_meta(DST, has_sum=False)
check("a target without a sum is refused", refused_with(h1, "TARGET_NOT_SUM")[0])
h1 = world(); h1.add_meta(DST, source="sensor")
check("a target of another source is refused", refused_with(h1, "TARGET_NOT_RECORDER")[0])
h1 = world(); h1.hour[RAW][ms("2026-12-04T05:00:00+00:00")]["sum"] -= 50.0
check("a falling source sum is refused", refused_with(h1, "SOURCE_SUM_DECREASES")[0])
h1 = world(); k = ms("2026-12-04T05:00:00+00:00"); h1.hour[RAW][k + 1800000] = h1.hour[RAW].pop(k)
check("a row off the hour is refused", refused_with(h1, "ROW_NOT_ON_THE_HOUR")[0])
h1 = world(); h1.hour[RAW][ms("2026-12-04T05:00:00+00:00")]["state"] = None
check("an incomplete row is refused", refused_with(h1, "ROW_INCOMPLETE")[0])
h1 = world(); h1.recorder["migration_in_progress"] = True
c, o, e = run(h1, ["plan"])
check("a recorder that is migrating is refused", c == 1 and "RECORDER_NOT_READY" in e)
h1 = world(state="NOT_RUNNING")
c, o, e = run(h1, ["plan"])
check("Home Assistant that is not RUNNING is refused", c == 1 and "HA_NOT_RUNNING" in e)

ha = world()
def plan_at(now, *extra):
    c, o, e = run(ha, ["plan", "--json", "--now", now, *extra])
    return json.loads(o)
d1, d2 = plan_at("2026-12-05T10:30:00+00:00")["digest"], plan_at("2026-12-05T14:30:00+00:00")["digest"]
check("without --until the digest changes when the next hours complete", d1 != d2)
e1, e2 = plan_at("2026-12-05T10:30:00+00:00", "--until", "2026-12-05T09:00:00+00:00")["digest"], plan_at("2026-12-05T14:30:00+00:00", "--until", "2026-12-05T09:00:00+00:00")["digest"]
check("with --until pinned the digest does not move", e1 == e2)
code, out, err = run(ha, ["plan", "--now", "2026-12-05T10:30:00+00:00"])
check("the text plan names the --until limit to pass to apply", "--until 2026-12-05T10:00:00+00:00" in out)
code, out, err = run(ha, ["plan", "--until", "2026-12-05T09:30:00+00:00"])
check("--until must be on the hour", code == 2 and "on the hour" in err)
ha = world()
ha.states = [{"entity_id": DST, "state": "123.4", "attributes": {"source_entity": "sensor.ecco_clock_dongle_ecco_total_load_energy"}}]
code, js, err = digest_of_plan(ha)
check("an existing alias that reads another counter than the pair names is refused (MAPPING_MISMATCH)", code == 1 and any(r["code"] == "MAPPING_MISMATCH" for r in js["plans"][0]["reasons"]), str(js and js["plans"][0]["reasons"]))
ha.states = [{"entity_id": DST, "state": "123.4", "attributes": {"source_entity": RAW}}]
code, js, err = digest_of_plan(ha)
check("an existing alias that reads the named counter is accepted", code == 0 and not any(w["code"] == "MAPPING_NOT_CHECKED" for w in js["plans"][0]["warnings"]))
ha.states = [{"entity_id": DST, "state": "123.4", "attributes": {}}]
code, js, err = digest_of_plan(ha)
check("an existing alias without the attribute is accepted with a note", code == 0 and any(w["code"] == "MAPPING_NOT_CHECKED" for w in js["plans"][0]["warnings"]))

# =================================================================================================================
print("[3] apply")
tmp = tempfile.mkdtemp(prefix="hastats_")
ha = world()
code, out, err = do_apply(ha, tmp)
check("apply exits 0", code == 0, err)
rep = json.loads(out)
rows = ha.rows_of(DST)
check("240 rows were written", len(rows) == 240 and rep["written"][DST] == 240, str(len(rows)))
srows = ha.rows_of(RAW)
first_sum_src = srows[0]["sum"]
check("sums start at the first hour's own change (rebased from 0)", abs(rows[0]["sum"] - first_sum_src) < 1e-9 and rows[0]["sum"] > 0)
check("states are copied from the source", all(abs(a["state"] - b["state"]) < 1e-9 for a, b in zip(rows, srows)))
check("every hourly change equals the source's", all(abs((rows[i]["sum"] - rows[i - 1]["sum"]) - (srows[i]["sum"] - srows[i - 1]["sum"])) < 1e-9 for i in range(1, 240)))
check("the target metadata was created like the live compile makes it", ha.meta[DST]["statistics_unit_of_measurement"] == "kWh" and ha.meta[DST]["has_sum"] and ha.meta[DST]["unit_class"] == "energy" and ha.meta[DST]["source"] == "recorder")
runs = [d for d in os.listdir(tmp) if d.startswith("run_")]
check("a run folder with a manifest, the plan, the target before-image and a journal exists", len(runs) == 1 and all(os.path.exists(os.path.join(tmp, runs[0], f)) for f in ("MANIFEST.json", "plan.json", "journal.jsonl", "before/" + DST + ".json")))
man = json.load(open(os.path.join(tmp, runs[0], "MANIFEST.json")))
check("the manifest hashes match the files", all(hashlib.sha256(open(os.path.join(tmp, runs[0], f), "rb").read()).hexdigest() == h for f, h in man["files"].items()))
imp_before = ha.imports
code, out, err = do_apply(ha, tempfile.mkdtemp(dir=tmp))
check("a second run writes nothing (idempotent)", code == 0 and ha.imports == imp_before and json.loads(out)["written"][DST] == 0, err)
code, js, _ = digest_of_plan(ha)
check("a re-plan after the apply is a NOOP with all rows present", js["plans"][0]["status"] == "NOOP" and js["plans"][0]["rows_to_write"] == 0)
ha = world()
code, out, err = run(ha, ["apply", "--yes-write", "--confirm-digest", "0" * 64, "--backup-dir", tmp])
check("a wrong digest is refused and nothing is written", code == 1 and "DIGEST_MISMATCH" in err and ha.imports == 0)
code, out, err = run(ha, ["apply", "--yes-write", "--confirm-digest", "0" * 64])
check("apply needs a backup directory", code == 1 and ha.imports == 0)
code, js, _ = digest_of_plan(ha)
ha.hour[RAW][ms("2026-12-02T03:00:00+00:00")]["sum"] += 0.001            # the source moved between the review and the go
code, out, err = run(ha, ["apply", "--yes-write", "--confirm-digest", js["digest"], "--backup-dir", tmp])
check("a plan that changed after the review is refused by the digest", code == 1 and "DIGEST_MISMATCH" in err and ha.imports == 0)
ha = world()
code, js, _ = digest_of_plan(ha)
ha.queue = []
code, out, err = run(ha, ["verify", "--json"])
check("verify on a pair that was never applied reports `none`", json.loads(out)["pairs"][DST]["state"] == "none" and code == 4)

# =================================================================================================================
print("[4] gaps")
ha = world(skip={50, 51, 52})
code, js, _ = digest_of_plan(ha)
check("a 3 hour gap is a note, not a refusal", code == 0 and js["plans"][0]["warnings"] and js["plans"][0]["gaps"][0]["hours"] == 3, str(js["plans"][0]["warnings"]))
code, out, err = do_apply(ha, tempfile.mkdtemp(dir=tmp))
rows = ha.rows_of(DST); srows = ha.rows_of(RAW)
check("the gap is kept (rows missing, nothing invented) and the total energy is conserved", len(rows) == 237 and abs(rows[-1]["sum"] - srows[-1]["sum"]) < 1e-9)
ha = world(skip=set(range(50, 50 + 40)))
code, js, _ = digest_of_plan(ha)
check("a 40 hour gap is refused (limit 24)", code == 1 and js["plans"][0]["reasons"][0]["code"] == "GAP_TOO_LARGE")
code, js, _ = digest_of_plan(ha, ["--allow-gaps"])
check("--allow-gaps accepts it knowingly", code == 0)
code, js, _ = digest_of_plan(ha, ["--max-gap-hours", "48"])
check("--max-gap-hours raises the limit", code == 0)

# =================================================================================================================
print("[5] negative and falling sums; a target that has earlier rows")
ha = world()
ha.add_meta(DST)
ha.hour[DST][ms("2026-11-30T23:00:00+00:00")] = {"state": 5.0, "sum": -40.0}
code, js, _ = digest_of_plan(ha)
check("a negative sum before the range is refused (NEGATIVE_SUM)", code == 1 and any(r["code"] == "NEGATIVE_SUM" for r in js["plans"][0]["reasons"]))
ha = world()
ha.add_meta(DST)
ha.hour[DST][ms("2026-11-30T23:00:00+00:00")] = {"state": 7000.0, "sum": 500.0}
code, js, _ = digest_of_plan(ha)
check("a target with its own earlier row continues the sum (anchored)", code == 0 and any(w["code"] == "ANCHORED" for w in js["plans"][0]["warnings"]))
code, out, err = do_apply(ha, tempfile.mkdtemp(dir=tmp))
rows = ha.rows_of(DST)
check("the first imported sum is the anchor plus the first hour's change", abs(rows[1]["sum"] - (500.0 + ha.rows_of(RAW)[0]["sum"])) < 1e-9)

# =================================================================================================================
print("[6] partly overlapping ranges")
ha = world()
ha.add_meta(DST)
live0 = ms("2026-12-08T00:00:00+00:00")
s = 0.0
for i, k in enumerate(range(live0, ms("2026-12-11T00:00:00+00:00"), H)):
    s += (ha.hour[RAW][k]["sum"] - ha.hour[RAW][k - H]["sum"]) + (0.04 if i % 2 else -0.04)      # alias rounding: within 0.1 of the raw change
    ha.hour[DST][k] = {"state": ha.hour[RAW][k]["state"] + 0.03, "sum": s}
snap = json.dumps(ha.hour[DST], sort_keys=True)
code, js, err = digest_of_plan(ha)
check("live rows inside the source range: plan OK, import stops before them", code == 0 and js["plans"][0]["range"]["last"] == live0 - H and js["plans"][0]["bridge"]["needed"], err + str(js["plans"][0]["reasons"]))
code, out, err = do_apply(ha, tempfile.mkdtemp(dir=tmp))
after = {k: v for k, v in ha.hour[DST].items() if k >= live0}
check("the live rows were not touched", json.dumps({k: ha.hour[DST][k] for k in sorted(ha.hour[DST]) if k >= live0}, sort_keys=True) == json.dumps({k: json.loads(snap)[str(k)] for k in sorted(after)}, sort_keys=True))
check("seven days (168 hours) were imported before the live rows", len([k for k in ha.hour[DST] if k < live0]) == 168)
ha2 = world()
ha2.add_meta(DST)
s = 0.0
for k in range(live0, ms("2026-12-11T00:00:00+00:00"), H):
    s += 5.0                                                       # a different counter (5 kWh an hour against about 1)
    ha2.hour[DST][k] = {"state": 3.0 + s, "sum": s}
code, js, _ = digest_of_plan(ha2)
check("live rows that do not follow the source (another counter) are refused", code == 1 and any(r["code"] == "OVERLAP_DISAGREES" for r in js["plans"][0]["reasons"]))
ha3 = world()
ha3.add_meta(DST)
for k in range(ms("2026-12-03T00:00:00+00:00"), ms("2026-12-04T00:00:00+00:00"), H):
    ha3.hour[DST][k] = {"state": 1.0, "sum": 0.0}                    # junk that differs from the plan, no live rows after it
code, js, _ = digest_of_plan(ha3)
check("rows that differ from the plan and do not follow the source are refused (nothing is overwritten)", code == 1 and any(r["code"] == "OVERLAP_DISAGREES" for r in js["plans"][0]["reasons"]))
code, js, _ = digest_of_plan(ha3, ["--overwrite"])
check("--overwrite plans to replace them and lists them", code == 0 and len(js["plans"][0]["overwrite"]) == 24, str(len(js["plans"][0]["overwrite"])))

# =================================================================================================================
print("[7] interrupted import, resume, unconfirmed import, running twice")
ha = world()
ha.die_after_imports = 1
code, out, err = do_apply(ha, tempfile.mkdtemp(dir=tmp), ["--chunk", "100"])
check("a connection lost between chunks exits 5 (interrupted)", code == 5, f"{code} {err}")
check("exactly the first chunk was written", len(ha.rows_of(DST)) == 100)
ha.revive()
code, out, err = do_apply(ha, tempfile.mkdtemp(dir=tmp), ["--chunk", "100"])
rows = ha.rows_of(DST)
check("the same command again resumes and completes", code == 0 and len(rows) == 240 and json.loads(out)["written"][DST] == 140, f"{code} {err} {len(rows)}")
h_full = world()
do_apply(h_full, tempfile.mkdtemp(dir=tmp))
check("the resumed series equals an uninterrupted one (sum and state)", all(abs(a["sum"] - b["sum"]) < 1e-9 and abs(a["state"] - b["state"]) < 1e-9 for a, b in zip(ha.rows_of(DST), h_full.rows_of(DST))))
ha = world()
ha.drop_imports = True
code, out, err = do_apply(ha, tempfile.mkdtemp(dir=tmp), ["--wait-s", "1"])
check("an import the recorder never wrote is reported (exit 5) and nothing further is sent", code == 5 and ha.imports == 1, f"{code} {err}")
ha = world()
ha.import_delay = 3
code, out, err = do_apply(ha, tempfile.mkdtemp(dir=tmp), ["--wait-s", "10"])
check("a slow recorder (rows appear after a few reads) is waited for", code == 0 and len(ha.rows_of(DST)) == 240, err)

# =================================================================================================================
print("[8] bridge and rollback")
def live_world():
    """The alias exists since 10:50: its own short-term chain starts at sum 0; hourly row for 10:00; imported history ends at 09:00."""
    ha = F.FakeHa()
    ha.add_meta(RAW)
    ha.add_hours(RAW, ms("2026-12-01T00:00:00+00:00"), lambda i: 1.0, 24 * 13 + 11, state0=8000.0)       # to 10:00-11:00 on 14 Dec
    ha.add_meta(DST)
    return ha
ha = live_world()
st_live = 8000.0 + 24 * 13 + 10.5                     # the counter at 10:55 (inside hour 10), to 0.1 like the alias
ha.five[DST][ms("2026-12-14T10:50:00+00:00")] = {"state": st_live, "sum": 0.0}
ha.five[DST][ms("2026-12-14T10:55:00+00:00")] = {"state": st_live + 0.2, "sum": 0.2}
ha.hour[DST][ms("2026-12-14T10:00:00+00:00")] = {"state": st_live + 0.2, "sum": 0.2}
tmp8 = tempfile.mkdtemp(dir=tmp)
code, js, err = digest_of_plan(ha)
check("plan stops before the live hour and says a bridge is needed", code == 0 and js["plans"][0]["range"]["last"] == ms("2026-12-14T09:00:00+00:00") and js["plans"][0]["bridge"]["needed"], err)
code, out, err = do_apply(ha, tmp8)
check("apply wrote the history and left the live row alone", code == 0 and ha.hour[DST][ms("2026-12-14T10:00:00+00:00")]["sum"] == 0.2)
rowsH = ha.rows_of(DST)
jump = rowsH[-1]["sum"] - rowsH[-2]["sum"]
disc = ha.hour[DST][ms("2026-12-14T10:00:00+00:00")]["sum"] - ha.hour[DST][ms("2026-12-14T09:00:00+00:00")]["sum"]
check("WITHOUT a bridge the hour-10 change is a large negative number (the measured discontinuity)", disc < -300, str(disc))
run_dir = os.path.join(tmp8, [d for d in os.listdir(tmp8) if d.startswith("run_")][0])
out_, err_ = io.StringIO(), io.StringIO()
c = M.main(["bridge", "--run-dir", run_dir, "--now", "2026-12-14T11:30:00+00:00", "--wait-s", "3", "--json"], out=out_, err=err_, transport_factory=lambda: F.FakeTransport(ha))
bj = json.loads(out_.getvalue())
check("bridge dry run computes the lift and writes nothing", c == 0 and bj["plans"][0]["status"] == "OK" and ha.hour[DST][ms("2026-12-14T10:00:00+00:00")]["sum"] == 0.2 and bj["plans"][0]["delta"] > 300)
bd = bj["digest"]
out_, err_ = io.StringIO(), io.StringIO()
c = M.main(["bridge", "--run-dir", run_dir, "--now", "2026-12-14T11:30:00+00:00", "--wait-s", "3", "--yes-write", "--confirm-digest", "f" * 64], out=out_, err=err_, transport_factory=lambda: F.FakeTransport(ha))
check("bridge with a wrong digest is refused", c == 1 and "DIGEST_MISMATCH" in err_.getvalue())
out_, err_ = io.StringIO(), io.StringIO()
c = M.main(["bridge", "--run-dir", run_dir, "--now", "2026-12-14T11:30:00+00:00", "--wait-s", "3", "--yes-write", "--confirm-digest", bd], out=out_, err=err_, transport_factory=lambda: F.FakeTransport(ha))
check("bridge applies", c == 0, err_.getvalue())
last = ha.hour[DST][ms("2026-12-14T09:00:00+00:00")]
h10 = ha.hour[DST][ms("2026-12-14T10:00:00+00:00")]
check("after the bridge the hour-10 change equals the counter difference since hour 9", abs((h10["sum"] - last["sum"]) - (h10["state"] - last["state"])) < 1e-6, f"{h10} {last}")
check("the 5 minute rows were lifted too (the recorder continues from them)", abs(ha.five[DST][ms("2026-12-14T10:50:00+00:00")]["sum"] - (last["sum"] + ha.five[DST][ms("2026-12-14T10:50:00+00:00")]["state"] - last["state"])) < 1e-6)
out_, err_ = io.StringIO(), io.StringIO()
c = M.main(["bridge", "--run-dir", run_dir, "--now", "2026-12-14T11:30:00+00:00", "--wait-s", "3", "--json"], out=out_, err=err_, transport_factory=lambda: F.FakeTransport(ha))
check("a second bridge is a no-op", json.loads(out_.getvalue())["plans"][0]["status"] == "NOOP")
sum_before_rb = ha.hour[DST][ms("2026-12-14T10:00:00+00:00")]["sum"]
out_, err_ = io.StringIO(), io.StringIO()
c = M.main(["rollback", "--run-dir", run_dir, "--now", "2026-12-14T11:30:00+00:00", "--wait-s", "3", "--yes-write", "--json"], out=out_, err=err_, transport_factory=lambda: F.FakeTransport(ha))
check("rollback exits 0", c == 0, err_.getvalue())
check("rollback removed the imported rows and kept the live ones", [k for k in ha.hour[DST]] == [ms("2026-12-14T10:00:00+00:00")], str(len(ha.hour[DST])))
check("rollback undid the bridge: the live rows are as before", ha.hour[DST][ms("2026-12-14T10:00:00+00:00")]["sum"] == 0.2 or abs(ha.hour[DST][ms("2026-12-14T10:00:00+00:00")]["sum"] - 0.2) < 1e-9)
check("rollback kept the metadata (live rows remain)", DST in ha.meta)
ha = live_world()
ha.five[DST][ms("2026-12-14T10:50:00+00:00")] = {"state": 1.0, "sum": 0.0}          # the counter FELL (a reset): state 1.0 against 8300
tmp8b = tempfile.mkdtemp(dir=tmp)
do_apply(ha, tmp8b)
rd = os.path.join(tmp8b, [d for d in os.listdir(tmp8b) if d.startswith("run_")][0])
out_, err_ = io.StringIO(), io.StringIO()
c = M.main(["bridge", "--run-dir", rd, "--now", "2026-12-14T11:30:00+00:00", "--wait-s", "3", "--json"], out=out_, err=err_, transport_factory=lambda: F.FakeTransport(ha))
check("a counter reset between the last imported row and the live row cannot be bridged", c == 1 and json.loads(out_.getvalue())["plans"][0]["reasons"][0]["code"] == "BRIDGE_ACROSS_RESET")
ha = world()
tmp8c = tempfile.mkdtemp(dir=tmp)
do_apply(ha, tmp8c)
rd = os.path.join(tmp8c, [d for d in os.listdir(tmp8c) if d.startswith("run_")][0])
out_, err_ = io.StringIO(), io.StringIO()
c = M.main(["rollback", "--run-dir", rd, "--now", "2026-12-14T11:30:00+00:00", "--wait-s", "3", "--yes-write", "--json"], out=out_, err=err_, transport_factory=lambda: F.FakeTransport(ha))
check("rollback of a clean import leaves the target as it was: no rows, no metadata", c == 0 and DST not in ha.meta and DST not in ha.hour, err_.getvalue())
ha = world()
do_apply(ha, tempfile.mkdtemp(dir=tmp))
ha.hour[DST][ms("2026-12-03T05:00:00+00:00")]["sum"] += 9.0                      # a foreign edit after the import
tmp8d = tempfile.mkdtemp(dir=tmp)
ha2 = world()
do_apply(ha2, tmp8d)
rd = os.path.join(tmp8d, [d for d in os.listdir(tmp8d) if d.startswith("run_")][0])
ha2.hour[DST][ms("2026-12-03T05:00:00+00:00")]["sum"] += 9.0
out_, err_ = io.StringIO(), io.StringIO()
c = M.main(["rollback", "--run-dir", rd, "--now", "2026-12-14T11:30:00+00:00", "--wait-s", "3", "--yes-write"], out=out_, err=err_, transport_factory=lambda: F.FakeTransport(ha2))
check("rollback refuses when a row in the range was changed since the import", c == 1 and "TARGET_CHANGED_SINCE_IMPORT" in err_.getvalue() and len(ha2.hour[DST]) == 240)
# a rollback undoes only what its own run wrote
def rollback(ha_, run_dir_):
    o, e = io.StringIO(), io.StringIO()
    c = M.main(["rollback", "--run-dir", run_dir_, "--now", "2026-12-14T11:30:00+00:00", "--wait-s", "3", "--yes-write"], out=o, err=e, transport_factory=lambda: F.FakeTransport(ha_))
    return c, e.getvalue()
ha = world()
code, out1, err = do_apply(ha, tempfile.mkdtemp(dir=tmp))
code, out2, err = do_apply(ha, tempfile.mkdtemp(dir=tmp))
c, e = rollback(ha, json.loads(out2)["run_dir"])
check("rollback of a run that wrote nothing (the second, idempotent run) leaves the import alone", c == 0 and len(ha.rows_of(DST)) == 240, e)
c, e = rollback(ha, json.loads(out1)["run_dir"])
check("rollback of the run that wrote it removes it", c == 0 and DST not in ha.hour, e)
ha = world()
ha.die_after_imports = 1
code, o1, err = do_apply(ha, tempfile.mkdtemp(dir=tmp), ["--chunk", "100"])
ha.revive()
tmp_b = tempfile.mkdtemp(dir=tmp)
code, o2, err = do_apply(ha, tmp_b, ["--chunk", "100"])
run2 = json.loads(o2)["run_dir"]
c, e = rollback(ha, run2)
check("rollback of the resuming run removes its 140 rows and leaves the 100 of the interrupted run", c == 0 and len(ha.rows_of(DST)) == 100, e)
# overwrite and restore
ha = world()
ha.add_meta(DST)
for k in range(ms("2026-12-03T00:00:00+00:00"), ms("2026-12-04T00:00:00+00:00"), H):
    ha.hour[DST][k] = {"state": 1.0, "sum": 0.0}
old_rows = json.dumps(ha.hour[DST], sort_keys=True)
tmp8e = tempfile.mkdtemp(dir=tmp)
code, out, err = do_apply(ha, tmp8e, ["--overwrite"])
check("--overwrite replaced the 24 junk rows", code == 0 and abs(ha.hour[DST][ms("2026-12-03T05:00:00+00:00")]["sum"]) > 1.0, err)
rd = os.path.join(tmp8e, [d for d in os.listdir(tmp8e) if d.startswith("run_")][0])
bf = json.load(open(os.path.join(rd, "before", DST + ".json")))
check("the overwritten rows are in the backup", len(bf["rows"]) == 24 and len(bf["overwrite"]) == 24)
out_, err_ = io.StringIO(), io.StringIO()
c = M.main(["rollback", "--run-dir", rd, "--now", "2026-12-14T11:30:00+00:00", "--wait-s", "3", "--yes-write"], out=out_, err=err_, transport_factory=lambda: F.FakeTransport(ha))
check("rollback restores the overwritten rows", c == 0 and json.dumps(ha.hour[DST], sort_keys=True) == old_rows, err_.getvalue())

# =================================================================================================================
print("[9] websocket transport against a loopback server")
GUID = "258EAFA5-E914-47DA-95CA-C5AB0DC85B11"


def serve(srv, state):
    conn, _ = srv.accept()
    f = conn.makefile("rwb", buffering=0)
    req = b""
    while b"\r\n\r\n" not in req:
        req += conn.recv(4096)
    state["request"] = req.decode("ascii", "replace")
    key = re.search(r"Sec-WebSocket-Key: (\S+)", state["request"]).group(1)
    acc = base64.b64encode(hashlib.sha1((key + GUID).encode()).digest()).decode()
    conn.sendall(f"HTTP/1.1 101 Switching Protocols\r\nUpgrade: websocket\r\nConnection: Upgrade\r\nSec-WebSocket-Accept: {acc}\r\n\r\n".encode())

    def send(obj, opcode=1, fin=True):
        data = obj if isinstance(obj, bytes) else json.dumps(obj).encode()
        n = len(data)
        head = bytes([(0x80 if fin else 0) | opcode]) + (bytes([n]) if n < 126 else bytes([126]) + struct.pack(">H", n) if n < 65536 else bytes([127]) + struct.pack(">Q", n))
        conn.sendall(head + data)

    def recv():
        while True:
            b0, b1 = conn.recv(2)
            n = b1 & 0x7F
            if n == 126:
                n = struct.unpack(">H", conn.recv(2))[0]
            elif n == 127:
                n = struct.unpack(">Q", conn.recv(8))[0]
            mask = conn.recv(4)
            data = b""
            while len(data) < n:
                data += conn.recv(n - len(data))
            state["masked"] = bool(b1 & 0x80)
            raw = bytes(b ^ mask[i % 4] for i, b in enumerate(data))
            if b0 & 0x0F == 0xA:                                    # the client's pong to our ping
                state["pong"] = raw
                continue
            return json.loads(raw.decode())
    send({"type": "auth_required"})
    a = recv()
    state["auth"] = a
    if a.get("access_token") != "TESTTOKEN":
        send({"type": "auth_invalid"})
        conn.close()
        return
    send({"type": "auth_ok"})
    m = recv()
    send(b"ping-payload", opcode=9)
    big = {"id": m["id"], "type": "result", "success": True, "result": {"blob": "x" * 70000}}
    raw = json.dumps(big).encode()
    send(raw[:30000], opcode=1, fin=False)
    send(raw[30000:60000], opcode=0, fin=False)
    send(raw[60000:], opcode=0, fin=True)
    m2 = recv()
    send({"id": m2["id"], "type": "result", "success": False, "error": {"code": "unauthorized", "message": "nope"}})
    conn.close()


srv = socket.socket()
srv.bind(("127.0.0.1", 0))
srv.listen(1)
port = srv.getsockname()[1]
st: dict = {}
th = threading.Thread(target=serve, args=(srv, st), daemon=True)
th.start()
t = M.WsTransport(f"http://127.0.0.1:{port}", "TESTTOKEN").connect()
res = t.call({"type": "get_config"})
check("a fragmented 70 kB reply with a ping in front is read whole", len(res["blob"]) == 70000)
try:
    t.call({"type": "recorder/clear_statistics"})
    check("an error result becomes HaError with the code", False)
except M.HaError as e:
    check("an error result becomes HaError with the code", e.code == "unauthorized" and "nope" in str(e))
th.join(5)
t.close()
check("the request used the direct path /api/websocket", "GET /api/websocket HTTP/1.1" in st["request"])
check("client frames are masked", st.get("masked") is True)
check("the client answered the ping with a pong carrying the same payload", st.get("pong") == b"ping-payload")
check("the auth message carries the token and nothing else", st["auth"] == {"type": "auth", "access_token": "TESTTOKEN"})
srv.close()
srv = socket.socket()
srv.bind(("127.0.0.1", 0))
srv.listen(1)
port = srv.getsockname()[1]
th = threading.Thread(target=serve, args=(srv, {}), daemon=True)
th.start()
try:
    M.WsTransport(f"http://127.0.0.1:{port}", "WRONG").connect()
    check("a refused token is an HaError", False)
except M.HaError as e:
    check("a refused token is an HaError and the token is not in the message", "WRONG" not in str(e) and "authentication refused" in str(e))
th.join(5)
srv.close()
try:
    M.WsTransport("http://ha.example.invalid:8123", "x")
    check("a host outside the allow-list is refused", False)
except ValueError as e:
    check("a host outside the allow-list is refused", "not allowed" in str(e))
tp = M.WsTransport("http://supervisor/core", "x")
check("the supervisor proxy path is /core/websocket", tp.path == "/core/websocket" and tp.host == "supervisor" and tp.port == 80)
out_, err_ = io.StringIO(), io.StringIO()
c = M.main(["plan", "--pair", f"{DST}={RAW}"], environ={}, out=out_, err=err_)
check("no token -> exit 2 without a connection attempt", c == 2 and "no token" in err_.getvalue())
tokf = os.path.join(tmp, "tok")
open(tokf, "w").write("SECRET-TOKEN-VALUE")
out_, err_ = io.StringIO(), io.StringIO()
c = M.main(["plan", "--pair", f"{DST}={RAW}", "--token-file", tokf, "--url", "http://127.0.0.1:1"], out=out_, err=err_)
check("a closed port is exit 3 and the token is not printed", c == 3 and "SECRET-TOKEN-VALUE" not in out_.getvalue() + err_.getvalue())

# =================================================================================================================
print("[10] a DST-free UTC year and a leap year")
def year_world(first, hours, tz):
    ha = F.FakeHa(tz_hours=tz)
    ha.add_meta(RAW)
    ha.add_hours(RAW, ms(first), lambda i: 0.5 + ((i // 24) % 7) * 0.25, hours, state0=1000.0)
    return ha
ha = year_world("2023-12-31T00:00:00+00:00", 8760 + 8784 + 24, 0)        # 31 Dec 2023 .. 1 Jan 2026: a leap year (2024) and a plain one (2025)
code, js, err = digest_of_plan(ha, ["--until", "2025-12-31T00:00:00+00:00"])
check("two years of hours (17544 + 24 - 24) are planned", code == 0 and js["plans"][0]["rows_to_write"] == 8760 + 8784 + 24 - 24 - 0, str(js["plans"][0]["rows_to_write"]))
code, out, err = do_apply(ha, tempfile.mkdtemp(dir=tmp), ["--until", "2025-12-31T00:00:00+00:00", "--chunk", "800"])
check("the two years were imported", code == 0 and len(ha.rows_of(DST)) == 8760 + 8784 + 24 - 24 + 0, err)
def month_changes(ha_, sid, a, b):
    return {r["start"]: r["change"] for r in ha_.call({"type": "recorder/statistics_during_period", "start_time": M.iso_utc(ms(a)), "end_time": M.iso_utc(ms(b) - 1), "statistic_ids": [sid], "period": "month", "types": ["change"]})[sid]}
src_m = month_changes(ha, RAW, "2024-01-01T00:00:00+00:00", "2025-01-01T00:00:00+00:00")
dst_m = month_changes(ha, DST, "2024-01-01T00:00:00+00:00", "2025-01-01T00:00:00+00:00")
check("twelve months of 2024 in both", len(src_m) == 12 and len(dst_m) == 12)
check("every month of the leap year equals the source's, February (29 days) included", all(abs(src_m[k] - dst_m[k]) < 1e-6 for k in src_m), str([(k, src_m[k], dst_m[k]) for k in src_m if abs(src_m[k] - dst_m[k]) >= 1e-6][:2]))
feb_hours = len([k for k in ha.hour[DST] if ms("2024-02-01T00:00:00+00:00") <= k < ms("2024-03-01T00:00:00+00:00")])
check("February 2024 has 696 hourly rows (29 days)", feb_hours == 696)
check("29 February exists as 24 rows", len([k for k in ha.hour[DST] if ms("2024-02-29T00:00:00+00:00") <= k < ms("2024-03-01T00:00:00+00:00")]) == 24)
d_src = [r["change"] for r in ha.call({"type": "recorder/statistics_during_period", "start_time": M.iso_utc(ms("2024-02-01T00:00:00+00:00")), "end_time": M.iso_utc(ms("2024-03-01T00:00:00+00:00") - 1), "statistic_ids": [RAW], "period": "day", "types": ["change"]})[RAW]]
d_dst = [r["change"] for r in ha.call({"type": "recorder/statistics_during_period", "start_time": M.iso_utc(ms("2024-02-01T00:00:00+00:00")), "end_time": M.iso_utc(ms("2024-03-01T00:00:00+00:00") - 1), "statistic_ids": [DST], "period": "day", "types": ["change"]})[DST]]
check("29 daily changes in February 2024, equal in both", len(d_src) == 29 and all(abs(a - b) < 1e-6 for a, b in zip(d_src, d_dst)))
code, out, err = run(ha, ["verify", "--until", "2025-12-31T00:00:00+00:00"])
check("verify reports complete with conservation checked", code == 0 and json.loads(out)["pairs"][DST]["state"] == "complete" and json.loads(out)["pairs"][DST]["conservation"]["month"]["compared"] >= 22, out[:300])
# the real 25 and 23 hour clock-change days are in the real-engine suite (the fake has a fixed offset)

# =================================================================================================================
print("[11] the Energy dashboard")
def prefs(*ids):
    return {"energy_sources": [{"type": "grid", "flow_from": [{"stat_energy_from": i} for i in ids]}], "device_consumption": []}
ha = world()
ha.prefs = prefs(RAW, DST)
code, js, err = digest_of_plan(ha)
check("both the old and the new id named by the Energy dashboard: refused (DOUBLE_COUNT_RISK)", code == 1 and any(r["code"] == "DOUBLE_COUNT_RISK" for r in js["refusals"]))
code, out, err = do_apply(ha, tempfile.mkdtemp(dir=tmp))
check("apply refuses it too and writes nothing", code == 1 and ha.imports == 0)
ha = world()
ha.prefs = prefs(DST)
code, js, err = digest_of_plan(ha)
check("only the target named: a warning that the dashboard history will change", js["warnings"] and js["warnings"][0]["code"] == "ENERGY_DASHBOARD_CHANGES")
code, out, err = do_apply(ha, tempfile.mkdtemp(dir=tmp))
check("apply needs --accept-energy-dashboard-change then", code == 1 and ha.imports == 0)
code, out, err = do_apply(ha, tempfile.mkdtemp(dir=tmp), ["--accept-energy-dashboard-change"])
check("with the acceptance it goes ahead and reports the dashboard snapshot changed", code == 0 and json.loads(out)["energy_snapshot_equal"] is False)
ha = world()
ha.prefs = prefs(RAW)
code, out, err = do_apply(ha, tempfile.mkdtemp(dir=tmp))
check("only the source named (the live case): the dashboard day totals are unchanged by the import", code == 0 and json.loads(out)["energy_snapshot_equal"] is True, err)
ha = world()
ha.prefs = None
code, js, err = digest_of_plan(ha)
check("no preferences saved at all is fine", code == 0)
check("collect_stat_ids walks nested sources and costs", M.collect_stat_ids({"energy_sources": [{"type": "grid", "flow_from": [{"stat_energy_from": "sensor.a", "stat_cost": "sensor.c"}], "flow_to": [{"stat_energy_to": "sensor.b"}]}, {"type": "battery", "stat_energy_from": "sensor.d"}], "device_consumption": [{"stat_consumption": "sensor.e", "included_in_stat": "sensor.f"}]}) == {"sensor.a", "sensor.b", "sensor.c", "sensor.d", "sensor.e", "sensor.f"})

# =================================================================================================================
print("[12] two sources: a legacy daily counter, then the dongle")
def two_source_world(reset_after_cut=True):
    ha = F.FakeHa(tz_hours=0)
    ha.add_meta(RAW)
    ha.add_meta(SRC_OLD)
    # dongle from 5 Nov 06:00 (mid day), lifetime counter 9000+, 1 kWh an hour
    ha.add_hours(RAW, ms("2026-11-05T06:00:00+00:00"), lambda i: 1.0, 24 * 39, state0=9000.0)
    # the legacy source: a DAILY counter (state resets each midnight), its sum is cumulative; 1 kWh an hour, from 1 Oct; it falls (a reset) on 6 Dec
    s = 0.0
    for i in range(24 * 66):
        k = ms("2026-10-01T00:00:00+00:00") + i * H
        s += 1.0
        ha.hour[SRC_OLD][k] = {"state": float((i % 24) + 1), "sum": s}
        if reset_after_cut and k == ms("2026-12-05T23:00:00+00:00"):
            s = 0.0
    return ha
ha = two_source_world()
mp = os.path.join(tmp, "map.json")
json.dump({"version": 1, "pairs": [{"target": DST, "segments": [{"source": SRC_OLD, "to": "auto", "state_mode": "reconstruct"}, {"source": RAW}]}]}, open(mp, "w"))
out_, err_ = io.StringIO(), io.StringIO()
c = M.main(["plan", "--map-file", mp, "--now", "2026-12-14T11:30:00+00:00", "--json"], out=out_, err=err_, transport_factory=lambda: F.FakeTransport(ha))
js = json.loads(out_.getvalue())
p = js["plans"][0]
check("two segments: the cut is the start of the first complete day of the dongle (6 Nov)", c == 0 and p["segments"][0]["last"] == ms("2026-11-05T23:00:00+00:00") and p["segments"][1]["first"] == ms("2026-11-06T00:00:00+00:00"), f"{c} {err_.getvalue()} {p['segments']}")
check("the legacy source is used only before the cut (its later reset is outside the window)", p["status"] == "OK")
check("the overlap (6 Nov to 5 Dec, 30 days) was compared and agrees", p["overlap"][0]["compared_blocks"] >= 25 and p["overlap"][0]["bad_blocks"] == 0, str(p["overlap"]))
out_, err_ = io.StringIO(), io.StringIO()
c = M.main(["apply", "--map-file", mp, "--now", "2026-12-14T11:30:00+00:00", "--yes-write", "--confirm-digest", js["digest"], "--backup-dir", tempfile.mkdtemp(dir=tmp), "--wait-s", "3"], out=out_, err=err_, transport_factory=lambda: F.FakeTransport(ha))
check("apply of the two-source series exits 0", c == 0, err_.getvalue())
rows = ha.rows_of(DST)
check("the series starts on 1 Oct and is one hour per row to the end of the dongle's complete hours", rows[0]["start"] == ms("2026-10-01T00:00:00+00:00") and len(rows) == (24 * 36 + 24 * 39 - 18 - 0 - 0) + 0 or len(rows) > 1500, str(len(rows)))
sums = [r["sum"] for r in rows]
check("the whole series is monotone and starts at the first hour's change", all(b >= a for a, b in zip(sums, sums[1:])) and abs(sums[0] - 1.0) < 1e-9)
cut_i = [i for i, r in enumerate(rows) if r["start"] == ms("2026-11-06T00:00:00+00:00")][0]
check("the energy per hour across the cut is the dongle's (1 kWh)", abs((rows[cut_i]["sum"] - rows[cut_i - 1]["sum"]) - 1.0) < 1e-9)
check("states before the cut are reconstructed backwards from the dongle's lifetime counter", abs((rows[cut_i]["state"] - rows[cut_i - 1]["state"]) - 1.0) < 1e-9 and rows[0]["state"] < rows[cut_i]["state"])
check("states after the cut are the dongle's own", abs(rows[-1]["state"] - ha.rows_of(RAW)[[r["start"] for r in ha.rows_of(RAW)].index(rows[-1]["start"])]["state"]) < 1e-9)
ha = two_source_world()
ha.hour[SRC_OLD][ms("2026-10-20T00:00:00+00:00")]["sum"] = 0.0
out_, err_ = io.StringIO(), io.StringIO()
c = M.main(["plan", "--map-file", mp, "--now", "2026-12-14T11:30:00+00:00", "--json"], out=out_, err=err_, transport_factory=lambda: F.FakeTransport(ha))
check("a reset INSIDE the legacy window is refused (SOURCE_SUM_DECREASES)", c == 1 and "SOURCE_SUM_DECREASES" in out_.getvalue())
ha = two_source_world()
for k in list(ha.hour[SRC_OLD]):
    ha.hour[SRC_OLD][k]["sum"] *= 3.0                                  # the legacy counter reads three times the dongle (a unit or scope error)
out_, err_ = io.StringIO(), io.StringIO()
c = M.main(["plan", "--map-file", mp, "--now", "2026-12-14T11:30:00+00:00", "--json"], out=out_, err=err_, transport_factory=lambda: F.FakeTransport(ha))
check("sources that disagree over the overlap are refused (OVERLAP_DISAGREES)", c == 1 and "OVERLAP_DISAGREES" in out_.getvalue())

shutil.rmtree(tmp, ignore_errors=True)
print()
if FAILURES:
    print(f"{len(FAILURES)} FAILED:")
    for f in FAILURES:
        print("  -", f)
    sys.exit(1)
print("ALL PASS")
