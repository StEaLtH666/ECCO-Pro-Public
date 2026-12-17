#!/usr/bin/env python3
"""Re-grade with the owner's rulings (intelligence/regrade.py), on SYNTHETIC grade rows in the published row shape
({id, result, summary, evidence}); no real grade, site value or recorded data is used.

  [1] the rulings are data with the statuses the record gives (RULED / OPEN) and are immutable; no threshold is changed
  [2] Q8 on the three formal checkpoints: inside, one outside, no read near a checkpoint, intermediate reads kept
  [3] T3: the four by-design classes, the boundary lead edge, an unexplained row, a partial list, stale minutes
  [4] T2, T4, T7: both readings shown, never chosen
  [5] Q2, Q3, Q4, Q7, Q9: the caps of the rulings; nothing is ever turned into a PASS
  [6] the overall line never says ACCEPTED; a malformed row never raises
  [7] T11 once PR-7 is live: three whole publication windows, faults, the change of clocks
  [8] pure and read-only (static)
"""

from __future__ import annotations

import ast
import copy
import json
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from intelligence import regrade as rg  # noqa: E402

FAILURES: list[str] = []


def check(name: str, condition: bool, detail: str = "") -> None:
    if condition:
        print(f"  PASS  {name}")
    else:
        FAILURES.append(name)
        print(f"  FAIL  {name}" + (f" - {detail}" if detail else ""))


def row(rid, result, **ev):
    return {"id": rid, "result": result, "summary": "synthetic", "evidence": ev}


def table(by):
    return [r for r in by]


def get(out, rid):
    return next(r for r in out["rows"] if r["id"] == rid)


# ---------------------------------------------------------------- [1] rulings
print("[1] the rulings")
R = rg.RULINGS
check("Q8 (A11), Q2 and Q3 (A1, A3), Q4 (A6), Q7 (A9), Q9 (A10) and the overlay wording (A8) are RULED",
      all(R[k]["status"] == rg.RULED for k in ("A1", "A3", "A6", "A8", "A9", "A10", "A11")))
check("the T3 hand grading and the T2, T4, T7 record are OPEN (master record line 332)", R["T3"]["status"] == "OPEN" and R["T2T4T7"]["status"] == "OPEN")
check("Q8 is the three formal checkpoints", R["A11"]["rule"] == "THREE_FORMAL_CHECKPOINTS" and R["A11"]["date"] == "2026-11-20")
check("there is no 'accept helper missing' switch: the ruling says False and regrade() has no such parameter",
      R["A6"]["accept_helper_missing"] is False and "accept_helper_missing" not in rg.regrade.__code__.co_varnames)
try:
    R["A11"]["rule"] = "x"
    immutable = False
except TypeError:
    immutable = True
try:
    R["new"] = {}
    immutable = immutable and False
except TypeError:
    pass
check("the rulings cannot be changed at run time", immutable)
check("the four T3 classes are the ones the owner ruled by design",
      dict(rg.T3_CLASSES) == {"predicted_day_load": "local_midnight", "pv_tomorrow": "local_midnight", "dump_to_grid": "window_start",
                              "charge_target": "window_end"})

# ---------------------------------------------------------------- [2] Q8
print("[2] Q8")
T = datetime(2030, 3, 1, 12, 0, tzinfo=timezone.utc)


def q8(diffs, band=8.0):
    return row("Q8", "FAIL", diffs_pct=[[(T + timedelta(hours=h)).isoformat(), 33.0, d] for h, d in diffs], band_pct=band)


CP = {"commissioning": (T + timedelta(hours=0)).isoformat(), "h72": (T + timedelta(hours=72)).isoformat(), "d7": (T + timedelta(hours=168)).isoformat()}
diffs_ok = [(0, 4.4), (12, 9.5), (24, 3.0), (48, 12.0), (72, 5.0), (96, 2.0), (120, 17.0), (144, 4.0), (168, 7.9)]
o = get(rg.regrade([q8(diffs_ok)], context={"q8_checkpoints": CP}), "Q8")
check("three checkpoints inside: PASS on the ruling, the original FAIL stays visible", o["regraded"] == "PASS" and o["as_graded"] == "FAIL" and o["status"] == rg.RULED
      and any("original grade is FAIL" in n for n in o["notes"]))
check("the intermediate out-of-band reads are listed, not hidden", [x["diff_pct"] for x in o["detail"]["daily_reads_outside"]] == [9.5, 12.0, 17.0])
check("each checkpoint names the read it was judged on", o["detail"]["checkpoints"]["h72"]["read"].startswith("2030-03-04T12:00") and o["detail"]["checkpoints"]["d7"]["diff_pct"] == 7.9)
bad = get(rg.regrade([q8([(0, 4.4), (72, 8.01), (168, 1.0)])], context={"q8_checkpoints": CP}), "Q8")
check("one checkpoint just outside the band is FAIL", bad["regraded"] == "FAIL" and bad["detail"]["checkpoints"]["h72"]["verdict"] == "FAIL")
edge = get(rg.regrade([q8([(0, 8.0), (72, -8.0), (168, 0.0)])], context={"q8_checkpoints": CP}), "Q8")
check("the band edge is inside, on both signs", edge["regraded"] == "PASS")
far = get(rg.regrade([q8([(0, 1.0), (72, 1.0), (168 + 13, 1.0)])], context={"q8_checkpoints": CP}), "Q8")
check("a checkpoint with no read within the tolerance is NOT_PROVEN, not guessed", far["regraded"] == "NOT_PROVEN" and far["detail"]["checkpoints"]["d7"]["read"] is None)
check("the tolerance edge is inclusive (12 hours)", get(rg.regrade([q8([(0, 1.0), (72, 1.0), (168 + 12, 1.0)])], context={"q8_checkpoints": CP}), "Q8")["regraded"] == "PASS")
near = get(rg.regrade([q8([(0, 1.0), (60, 9.0), (80, 1.0), (168, 1.0)])], context={"q8_checkpoints": CP}), "Q8")
check("the read NEAREST a checkpoint is used (72 h: the 80 h read, 8 hours away, not the 60 h read, 12 hours away)", near["regraded"] == "PASS"
      and near["detail"]["checkpoints"]["h72"]["diff_pct"] == 1.0)
check("a FAIL beats a NOT_PROVEN", get(rg.regrade([q8([(0, 50.0)])], context={"q8_checkpoints": CP}), "Q8")["regraded"] == "FAIL")
check("no context: NOT_ASSESSED, the grade stands as graded", get(rg.regrade([q8(diffs_ok)]), "Q8")["status"] == rg.NOT_ASSESSED
      and get(rg.regrade([q8(diffs_ok)]), "Q8")["regraded"] == "NOT_PROVEN")
check("a bad band or malformed reads are NOT_ASSESSED, never an exception", get(rg.regrade([row("Q8", "FAIL", diffs_pct="x", band_pct=0)], context={"q8_checkpoints": CP}), "Q8")["status"] == rg.NOT_ASSESSED)

# ---------------------------------------------------------------- [3] T3
print("[3] T3")
MID = [datetime(2030, 3, d, 0, 0, tzinfo=timezone.utc).isoformat() for d in range(1, 6)]
WS = [datetime(2030, 3, d, 0, 30, tzinfo=timezone.utc).isoformat() for d in range(1, 6)]
WE = [datetime(2030, 3, d, 5, 30, tzinfo=timezone.utc).isoformat() for d in range(1, 6)]
BND = {"local_midnight": MID, "window_start": WS, "window_end": WE}


def before(b, secs):
    return (datetime.fromisoformat(b) - timedelta(seconds=secs)).isoformat()


rows_by_design = [[before(MID[0], 60), "predicted_day_load"], [before(MID[1], 300), "pv_tomorrow"], [before(WS[2], 120), "dump_to_grid"],
                  [before(WE[3], 899), "charge_target"], [before(WE[4], 900), "charge_target"]]


def t3(rows, count=None, stale=0, gaps=()):
    return row("T3", "FAIL", input_expiring_while_polls_move=rows, input_expiring_count=len(rows) if count is None else count,
               stale_minutes=stale, publish_gaps_over_300s=list(gaps))


o = get(rg.regrade([t3(rows_by_design)], context={"t3_boundaries": BND}), "T3")
check("every row explained by the four classes, with 0 stale minutes: OWNER_DECISION_REQUIRED, FAIL as graded kept",
      o["status"] == rg.OWNER_DECISION and o["regraded"] == "FAIL" and o["detail"]["by_design"] == 5 and o["detail"]["other"] == [])
check("the lead edge is inclusive (900 s)", rg.T3_BOUNDARY_LEAD_S == 900 and o["detail"]["by_design"] == 5)
o2 = get(rg.regrade([t3(rows_by_design + [[before(WE[0], 901), "charge_target"]])], context={"t3_boundaries": BND}), "T3")
check("901 s before the boundary is NOT by design: FAIL stands (ruled)", o2["status"] == rg.RULED and o2["regraded"] == "FAIL" and len(o2["detail"]["other"]) == 1)
o3 = get(rg.regrade([t3(rows_by_design + [[(datetime.fromisoformat(WE[0]) + timedelta(seconds=5)).isoformat(), "charge_target"]])], context={"t3_boundaries": BND}), "T3")
check("a row AFTER the boundary is not by design", o3["regraded"] == "FAIL" and o3["status"] == rg.RULED)
o4 = get(rg.regrade([t3([[before(MID[0], 60), "charge_target"]])], context={"t3_boundaries": BND}), "T3")
check("an item against the wrong boundary is not by design (charge_target runs up to the window end, not midnight)", o4["status"] == rg.RULED and len(o4["detail"]["other"]) == 1)
o5 = get(rg.regrade([t3(rows_by_design, stale=3)], context={"t3_boundaries": BND}), "T3")
check("any stale minute keeps FAIL", o5["regraded"] == "FAIL" and o5["status"] == rg.RULED)
o6 = get(rg.regrade([t3(rows_by_design, gaps=[["a", "b"]])], context={"t3_boundaries": BND}), "T3")
check("a publish gap keeps FAIL", o6["regraded"] == "FAIL" and o6["status"] == rg.RULED)
o7 = get(rg.regrade([t3(rows_by_design, count=72)], context={"t3_boundaries": BND}), "T3")
check("a truncated list (5 listed of 72) cannot be explained: NOT_ASSESSED, FAIL as graded", o7["status"] == rg.NOT_ASSESSED and o7["regraded"] == "FAIL"
      and o7["detail"]["complete"] is False)
o7b = get(rg.regrade([t3(rows_by_design, count=72)], context={"t3_boundaries": BND, "t3_rows": rows_by_design * 14 + rows_by_design[:2]}), "T3")
check("the full list from the context completes it (72 rows)", o7b["detail"]["complete"] is True and o7b["status"] == rg.OWNER_DECISION)
o8 = get(rg.regrade([t3(rows_by_design)]), "T3")
check("without the boundary times: NOT_ASSESSED", o8["status"] == rg.NOT_ASSESSED)
check("a T3 that was not a FAIL is left alone", get(rg.regrade([row("T3", "PASS")]), "T3")["status"] == rg.AS_GRADED)

# ---------------------------------------------------------------- [4] T2 T4 T7
print("[4] T2, T4, T7")
base = [row("T2", "NOT_PROVEN"), row("T4", "NOT_PROVEN"), row("T7", "NOT_PROVEN")]
var = [row("T2", "PASS"), row("T4", "PASS"), row("T7", "NOT_PROVEN")]
out = rg.regrade(base, variant_rows=var)
check("a differing variant shows both readings and asks the owner", get(out, "T2")["status"] == rg.OWNER_DECISION and get(out, "T2")["detail"] == {"default": "NOT_PROVEN", "variant": "PASS"}
      and get(out, "T2")["regraded"] == "NOT_PROVEN")
check("an agreeing variant is as graded", get(out, "T7")["status"] == rg.AS_GRADED)
check("no variant supplied: NOT_ASSESSED, the default stands", get(rg.regrade(base), "T4")["status"] == rg.NOT_ASSESSED and get(rg.regrade(base), "T4")["regraded"] == "NOT_PROVEN")
check("the library never turns the default into a PASS by itself", all(r["regraded"] != "PASS" for r in rg.regrade(base, variant_rows=var)["rows"]))
check("the owner-decision list names the rows", rg.regrade(base, variant_rows=var)["owner_decision_required"] == ["T2", "T4"])

# ---------------------------------------------------------------- [5] Q2 Q3 Q4 Q7 Q9
print("[5] Q2, Q3, Q4, Q7, Q9")
check("Q2 and Q3 NOT_PROVEN stay NOT_PROVEN and carry the rulings", all(get(rg.regrade([row(i, "NOT_PROVEN")]), i)["regraded"] == "NOT_PROVEN" for i in ("Q2", "Q3")))
check("a PASS on an unknown or short day count is not recorded", get(rg.regrade([row("Q2", "PASS")]), "Q2")["regraded"] == "NOT_PROVEN"
      and get(rg.regrade([row("Q3", "PASS")], context={"q23_days": 6}), "Q3")["regraded"] == "NOT_PROVEN")
check("a PASS on seven complete days stands", get(rg.regrade([row("Q2", "PASS")], context={"q23_days": 7}), "Q2")["regraded"] == "PASS")
check("a FAIL is never softened", get(rg.regrade([row("Q3", "FAIL")]), "Q3")["regraded"] == "FAIL")
check("Q4 stays NOT_PROVEN even where the grade says PASS (no helper evidence)", get(rg.regrade([row("Q4", "PASS")]), "Q4")["regraded"] == "NOT_PROVEN"
      and get(rg.regrade([row("Q4", "NOT_PROVEN")]), "Q4")["regraded"] == "NOT_PROVEN" and get(rg.regrade([row("Q4", "FAIL")]), "Q4")["regraded"] == "FAIL")
check("Q4's note says assumed off, never verified off", any("assumed off" in n for n in get(rg.regrade([row("Q4", "NOT_PROVEN")]), "Q4")["notes"]))
check("Q7 is never better than UNCERTAIN", get(rg.regrade([row("Q7", "PASS")]), "Q7")["regraded"] == "UNCERTAIN" and get(rg.regrade([row("Q7", "UNCERTAIN")]), "Q7")["regraded"] == "UNCERTAIN"
      and get(rg.regrade([row("Q7", "FAIL")]), "Q7")["regraded"] == "FAIL")
check("Q9 PASS is provisional and makes no real-world claim", get(rg.regrade([row("Q9", "PASS")]), "Q9")["regraded"] == "PASS (provisional, assumed band)"
      and any("no claim of real-world efficiency" in n for n in get(rg.regrade([row("Q9", "PASS")]), "Q9")["notes"]) and get(rg.regrade([row("Q9", "FAIL")]), "Q9")["regraded"] == "FAIL")
free = [row("T1", "PASS"), row("R5", "PASS"), row("T6", "REVIEW")]
out = rg.regrade(free)
check("rows without a ruling pass through unchanged", all(r["regraded"] == r["as_graded"] and r["status"] == rg.AS_GRADED and r["ruling"] is None for r in out["rows"]))

# ---------------------------------------------------------------- [6] overall
print("[6] overall")
check("any FAIL after the rulings: NOT ACCEPTED", rg.regrade([row("T1", "PASS"), row("Q3", "FAIL")])["overall"] == "NOT ACCEPTED")
check("no FAIL: NOT SETTLED, never ACCEPTED", rg.regrade([row("T1", "PASS")])["overall"] == "NOT SETTLED")
check("acceptance is never claimed and no threshold is changed", all(rg.regrade(x)["acceptance_claimed"] is False and rg.regrade(x)["no_threshold_changed"] is True
                                                                       for x in ([], [row("T1", "PASS")], base)))
check("a FAIL that only the daily Q8 reads cause is shown as PASS on the ruling and the overall line follows the regraded rows",
      rg.regrade([q8(diffs_ok), row("T1", "PASS")], context={"q8_checkpoints": CP})["overall"] == "NOT SETTLED")
hostile = [None, 5, "x", {"id": 5}, {"id": "Q8", "result": "FAIL", "evidence": "bad"}, {"id": "T3", "result": "FAIL", "evidence": None}, {"id": "Q9"}]
ho = rg.regrade(hostile, context={"q8_checkpoints": "x", "t3_boundaries": 5})
check("malformed rows never raise and are listed as NOT_ASSESSED where nothing can be said", len(ho["rows"]) == len(hostile) and ho["rows"][0]["status"] == rg.NOT_ASSESSED)
check("a non-list table is an empty table", rg.regrade("x")["rows"] == [] and rg.regrade(None)["rows"] == [])
inp = copy.deepcopy(base + [q8(diffs_ok)])
rg.regrade(inp, context={"q8_checkpoints": CP}, variant_rows=var)
check("the inputs are unchanged", inp == copy.deepcopy(base + [q8(diffs_ok)]))
check("the table is JSON-safe", json.dumps(rg.regrade([q8(diffs_ok), t3(rows_by_design)], context={"q8_checkpoints": CP, "t3_boundaries": BND}), allow_nan=False) != "")

# ---------------------------------------------------------------- [7] T11
print("[7] T11")
LON = ZoneInfo("Europe/London")
PR7 = datetime(2030, 3, 1, 10, 0, tzinfo=timezone.utc)


def cycles(start, hours, codes_fn, step_min=30):
    out, t = [], start
    while t < start + timedelta(hours=hours):
        out.append({"t": t.isoformat(), "computed": True, "codes": codes_fn(t.astimezone(LON))})
        t += timedelta(minutes=step_min)
    return out


def good(lt):
    return ["TARIFF_VERIFIED"] if lt.hour >= 16 else ["TARIFF_COVERAGE_SHORT"]


now = datetime(2030, 3, 6, 0, 0, tzinfo=timezone.utc)
allc = cycles(datetime(2030, 3, 1, 16, 0, tzinfo=timezone.utc), 24 * 4, good)
g = rg.grade_t11(allc, pr7_live_at=PR7.isoformat(), tz=LON, now=now)
check("three clean whole windows: PASS with the counts", g["result"] == "PASS" and len(g["windows"]) == 3 and all(w["faults"] == 0 and w["computed_cycles"] == 48 for w in g["windows"]), str(g)[:300])
check("PR-7 not live: NOT_GRADED", rg.grade_t11(allc, pr7_live_at=None, tz=LON, now=now)["result"] == "NOT_GRADED"
      and rg.grade_t11(allc, pr7_live_at=None, tz=LON, now=now)["reason"] == "PR7_NOT_LIVE")
few = rg.grade_t11(allc, pr7_live_at=PR7.isoformat(), tz=LON, now=datetime(2030, 3, 4, 15, 59, tzinfo=timezone.utc))
check("fewer than three whole windows after PR-7: NOT_GRADED", few["result"] == "NOT_GRADED" and few["reason"] == "FEWER_THAN_THREE_WHOLE_WINDOWS" and few["windows"] == 2)
check("exactly at the end of the third window it is graded", rg.grade_t11(allc, pr7_live_at=PR7.isoformat(), tz=LON, now=datetime(2030, 3, 4, 16, 0, tzinfo=timezone.utc))["result"] == "PASS")


def with_fault(lt):
    c = good(lt)
    return ["TARIFF_COVERAGE_SHORT"] if (lt.day == 3 and lt.hour == 17) else c


gf = rg.grade_t11(cycles(datetime(2030, 3, 1, 16, 0, tzinfo=timezone.utc), 24 * 4, with_fault), pr7_live_at=PR7.isoformat(), tz=LON, now=now)
check("a COVERAGE_SHORT cycle AFTER the publication is a fault (the table must be verified from then on)", gf["result"] == "FAIL" and sum(w["faults"] for w in gf["windows"]) == 2)


def unusable_before(lt):
    return ["TARIFF_NOT_FRESH"] if (lt.day == 2 and lt.hour == 9) else good(lt)


check("an unusable code before the publication is a fault", rg.grade_t11(cycles(datetime(2030, 3, 1, 16, 0, tzinfo=timezone.utc), 24 * 4, unusable_before),
                                                                         pr7_live_at=PR7.isoformat(), tz=LON, now=now)["result"] == "FAIL")
withcheap = rg.grade_t11(cycles(datetime(2030, 3, 1, 16, 0, tzinfo=timezone.utc), 24 * 4, lambda lt: good(lt) + ["TARIFF_NO_CHEAP_RUN"]), pr7_live_at=PR7.isoformat(), tz=LON, now=now)
check("cheap-run codes beside TARIFF_VERIFIED describe the shape and are no fault (A47)", withcheap["result"] == "PASS")
notcomp = [dict(c, computed=False, codes=["TARIFF_NOT_FRESH"]) if i % 5 == 0 else c for i, c in enumerate(allc)]
check("cycles that did not compute are not counted (A45)", rg.grade_t11(notcomp, pr7_live_at=PR7.isoformat(), tz=LON, now=now)["result"] == "PASS")
gap_cycles = [c for c in allc if not ("2030-03-02T16" <= c["t"] < "2030-03-03T16")]
gg = rg.grade_t11(gap_cycles, pr7_live_at=PR7.isoformat(), tz=LON, now=now)
check("a window with no computed cycle is NOT_PROVEN, never a vacuous PASS", gg["result"] == "NOT_PROVEN" and gg["reason"] == "A_WINDOW_HAS_NO_COMPUTED_CYCLE"
      and sum(1 for w in gg["windows"] if w["computed_cycles"] == 0) == 1)
# clocks go forward 2030-03-31 01:00 UTC: the publication stays 16:00 on the wall clock (15:00 UTC afterwards)
pr7_dst = datetime(2030, 3, 29, 10, 0, tzinfo=timezone.utc)
now_dst = datetime(2030, 4, 3, 0, 0, tzinfo=timezone.utc)
dst_cycles = cycles(datetime(2030, 3, 29, 16, 0, tzinfo=timezone.utc), 24 * 5, good)
gd = rg.grade_t11(dst_cycles, pr7_live_at=pr7_dst.isoformat(), tz=LON, now=now_dst)
check("across the change of clocks the windows keep the wall-clock 16:00 and the grade stands", gd["result"] == "PASS" and gd["windows"][2]["from"] == "2030-03-31T15:00:00Z"
      and gd["windows"][1]["from"] == "2030-03-30T16:00:00Z", str([w["from"] for w in gd["windows"]]))
check("a naive 'now' or a malformed cycle list never raises", rg.grade_t11([None, 5, {"t": "x"}], pr7_live_at=PR7.isoformat(), tz=LON, now=datetime(2030, 3, 6))["result"] == "NOT_GRADED")

# ---------------------------------------------------------------- [8] static
print("[8] static")
src = ROOT / "intelligence" / "regrade.py"
text = src.read_text(encoding="utf-8")
mods = [(n.names[0].name if isinstance(n, ast.Import) else (n.module or "")).split(".")[0] for n in ast.walk(ast.parse(text))
        if isinstance(n, (ast.Import, ast.ImportFrom))]
check("it imports no os, network, process, database, path or Home Assistant module",
      not set(mods) & {"os", "sys", "socket", "http", "urllib", "subprocess", "sqlite3", "pathlib", "requests", "homeassistant", "shutil", "time"}, str(mods))
low = text.lower()
check("it reads no clock", "datetime.now" not in low and ".today(" not in low and "time.time" not in low and "utcnow" not in low)
check("it carries no control vocabulary", not any(w in low for w in ("write_register", "modbus", "call_service", "mqtt", "api/services", "esphome.", "set_value")))
check("it writes no file", "open(" not in low and "write_text" not in low)
check("the module is plain ASCII", all(ord(ch) < 128 for ch in text))

print("")
if FAILURES:
    print(f"{len(FAILURES)} check(s) FAILED in the re-grade suite:")
    for f_ in FAILURES:
        print("  -", f_)
    sys.exit(1)
print("all re-grade checks passed")
