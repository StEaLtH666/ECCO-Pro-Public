#!/usr/bin/env python3
"""Solar input (intelligence/solar_input.py): the daily forecast-versus-actual scoring, the factor in use and the shade season check.

  [1] score_days: a held day, a day outside the band, the band boundary, every unscored reason, curtailed days, duplicates, hostile values
  [2] summarise: every figure recomputed independently, curtailed days excluded from the statistics, the window, the trend
  [3] dampening_state: each state, the factor capped at 1.00 (never boosts), the agreement with the scored median
  [4] season_check: every shade call against a rising, falling and flat ratio; never a pass without data; never changes a factor
  [5] cross-check against the real PvModel: its ratio equals the median of the scored ratios; the constants are the model's
  [6] build_block: several sources, labels only, bounded size, failures are small blocks with constant reasons, JSON-safe
  [7] nothing is applied: no I/O or control vocabulary (static), inputs unchanged, deterministic, the PV skill gate stays HELD
"""

from __future__ import annotations

import ast
import copy
import json
import math
import sys
from datetime import date, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from intelligence import pv, shade, solar_input as si, stats  # noqa: E402
from intelligence.config import SiteConfig  # noqa: E402
from intelligence.history import History, HourRecord  # noqa: E402
from intelligence.timeutil import HOUR, ts  # noqa: E402

FAILURES: list[str] = []


def check(name: str, condition: bool, detail: str = "") -> None:
    if condition:
        print(f"  PASS  {name}")
    else:
        FAILURES.append(name)
        print(f"  FAIL  {name}" + (f" - {detail}" if detail else ""))


D0 = date(2030, 1, 10)


def days(n: int, end: date = D0) -> list[date]:
    return [end - timedelta(days=k) for k in range(n, 0, -1)]


# ---------------------------------------------------------------- [1] score_days
print("[1] score_days")
fc = {D0 - timedelta(days=1): 10.0, D0 - timedelta(days=2): 10.0, D0 - timedelta(days=3): 10.0, D0 - timedelta(days=4): 0.5,
      D0 - timedelta(days=5): 10.0, D0 - timedelta(days=6): 10.0}
ac = {D0 - timedelta(days=1): 11.0, D0 - timedelta(days=2): 7.0, D0 - timedelta(days=3): 12.0, D0 - timedelta(days=4): 0.4,
      D0 - timedelta(days=6): 8.0}
rows = si.score_days(fc, ac, days=days(7), curtailed={D0 - timedelta(days=2)})
by = {r["day"]: r for r in rows}
r1, r2, r3 = by[(D0 - timedelta(days=1)).isoformat()], by[(D0 - timedelta(days=2)).isoformat()], by[(D0 - timedelta(days=3)).isoformat()]
check("seven days listed in the order given (oldest first)", [r["day"] for r in rows] == [d.isoformat() for d in days(7)])
check("a day inside the band is HELD with its ratio and error", r1["scored"] and r1["held"] is True and r1["ratio"] == 1.1 and r1["error_kwh"] == 1.0)
check("a day outside the band is scored and NOT held", r2["scored"] and r2["held"] is False and r2["ratio"] == 0.7)
just_out = si.score_days({D0 - timedelta(days=1): 10.0}, {D0 - timedelta(days=1): 12.01}, days=[D0 - timedelta(days=1)])[0]
check("the band boundary is held on both sides (exactly 20 percent) and just outside is not",
      r3["held"] is True and by[(D0 - timedelta(days=6)).isoformat()]["held"] is True and just_out["held"] is False)
check("a curtailed day is scored but marked", r2["curtailed"] is True and r2["scored"] is True and r1["curtailed"] is False)
check("a forecast below the minimum is listed and not scored", by[(D0 - timedelta(days=4)).isoformat()]["reason"] == si.R_TOO_SMALL
      and not by[(D0 - timedelta(days=4)).isoformat()]["scored"])
check("no actual is listed with its reason", by[(D0 - timedelta(days=5)).isoformat()]["reason"] == si.R_NO_ACTUAL)
check("no forecast is listed with its reason", rows[0]["reason"] == si.R_NO_FORECAST and rows[0]["forecast_kwh"] is None)
hostile = si.score_days({D0 - timedelta(days=1): float("nan"), D0 - timedelta(days=2): True, D0 - timedelta(days=3): "9",
                         D0 - timedelta(days=4): -1.0, D0 - timedelta(days=5): 5.0, D0 - timedelta(days=6): 5.0, D0 - timedelta(days=7): 5.0},
                        {D0 - timedelta(days=5): float("inf"), D0 - timedelta(days=6): -2.0, D0 - timedelta(days=7): True},
                        days=days(7))
check("NaN, bool, text and negative values are BAD_VALUE, never a number",
      len(hostile) == 7 and all(r["reason"] == si.R_BAD_VALUE and not r["scored"] and r["ratio"] is None for r in hostile),
      str([(r["day"], r["reason"]) for r in hostile]))
check("hostile rows are JSON-safe", json.dumps(hostile, allow_nan=False) != "")
dup = si.score_days({D0 - timedelta(days=1): 5.0}, {D0 - timedelta(days=1): 5.0}, days=[D0 - timedelta(days=1)] * 3 + ["x", None, 3])
check("a duplicate or non-date day is ignored", len(dup) == 1)

# ---------------------------------------------------------------- [2] summarise
print("[2] summarise")
F = [10.0, 8.0, 12.0, 9.0, 11.0, 10.0, 7.0, 6.0, 9.5, 10.5]
A = [9.0, 8.4, 6.0, 9.9, 10.0, 12.5, 7.7, 5.0, 9.0, 11.5]
fcs = {d: f for d, f in zip(days(10), F)}
acs = {d: a for d, a in zip(days(10), A)}
cut = {days(10)[2]}
rws = si.score_days(fcs, acs, days=days(10), curtailed=cut)
sm = si.summarise(rws)
used = [(f, a) for i, (f, a) in enumerate(zip(F, A)) if i != 2]
errs = [a - f for f, a in used]
check("n_scored, n_curtailed and n_used", (sm["n_scored"], sm["n_curtailed"], sm["n_used"]) == (10, 1, 9))
check("bias is the mean error of the used days", abs(sm["bias_kwh"] - round(sum(errs) / len(errs), 2)) < 1e-9)
check("MAE is the mean absolute error of the used days", abs(sm["mae_kwh"] - round(sum(abs(e) for e in errs) / len(errs), 2)) < 1e-9)
check("MAPE", abs(sm["mape_pct"] - round(100 * sum(abs(a - f) / f for f, a in used) / len(used), 1)) < 1e-9)
rat = sorted(round(a / f, 3) for f, a in used)
check("median ratio is the median of the used ratios", abs(sm["median_ratio"] - rat[len(rat) // 2]) < 1e-9, str(sm["median_ratio"]))
held = [abs(a - f) <= 0.2 * f for f, a in used]
check("held share", abs(sm["held_share"] - round(sum(held) / len(held), 3)) < 1e-9)
check("over and under counts are the not-held days by sign", sm["over_forecast_days"] == sum(1 for (f, a), h in zip(used, held) if not h and a < f)
      and sm["under_forecast_days"] == sum(1 for (f, a), h in zip(used, held) if not h and a > f))
check("a window shorter than the list uses the newest days only", si.summarise(rws, window_days=3)["window_days"] == 3)
check("a zero or negative window is empty, not an error", si.summarise(rws, window_days=0)["n_used"] == 0)
empty = si.summarise([])
check("no rows: every figure is None, never 0", empty["median_ratio"] is None and empty["bias_kwh"] is None and empty["trend"] is None)
tr = sm["trend"]
check("fewer than three used days in the earlier half: no trend (9 used days: 7 recent, 2 earlier)", tr is None)
flat = si.summarise(si.score_days({d: 10.0 for d in days(14)}, {d: 10.0 for d in days(14)}, days=days(14)))
check("a flat series has delta 0", flat["trend"] is not None and flat["trend"]["delta"] == 0.0 and flat["median_ratio"] == 1.0)
rising = {d: (8.0 if i < 7 else 10.0) for i, d in enumerate(days(14))}
sr = si.summarise(si.score_days({d: 10.0 for d in days(14)}, rising, days=days(14)))
check("a rising series has a positive delta equal to the difference of the halves", sr["trend"]["delta"] == 0.2, str(sr["trend"]))
ten = si.summarise(si.score_days({d: 10.0 for d in days(10)}, {d: 9.0 for d in days(10)}, days=days(10)))["trend"]
check("three used days in the earlier half is enough for a trend (10 used days: 7 recent, 3 earlier)",
      ten is not None and ten["recent_days"] == 7 and ten["earlier_days"] == 3 and ten["delta"] == 0.0)

# ---------------------------------------------------------------- [3] dampening_state
print("[3] dampening_state")
good = {"n_used": 10, "median_ratio": 1.0}
check("no model ratio: NO_MODEL and no factor", si.dampening_state(good, None)["state"] == si.S_NO_MODEL and si.dampening_state(good, None)["factor_in_use"] is None)
check("too few used days: INSUFFICIENT_DATA", si.dampening_state({"n_used": 3, "median_ratio": 0.5}, 0.7)["state"] == si.S_INSUFFICIENT)
check("a median inside the near-one band", si.dampening_state(good, 0.97)["state"] == si.S_NEAR_ONE)
check("the band edges are near one", si.dampening_state({"n_used": 9, "median_ratio": 0.85}, 0.9)["state"] == si.S_NEAR_ONE
      and si.dampening_state({"n_used": 9, "median_ratio": 1.15}, 1.0)["state"] == si.S_NEAR_ONE)
check("a low median is OVER_FORECASTING", si.dampening_state({"n_used": 9, "median_ratio": 0.6}, 0.62)["state"] == si.S_OVER)
check("a high median is UNDER_FORECASTING", si.dampening_state({"n_used": 9, "median_ratio": 1.4}, 1.38)["state"] == si.S_UNDER)
d = si.dampening_state({"n_used": 9, "median_ratio": 1.4}, 1.38, 7)
check("the factor is capped at 1.00 and the withheld boost is said", d["factor_in_use"] == 1.0 and d["boost_withheld"] is True and d["model_ratio"] == 1.38)
check("a model below 1 is the factor in use, unchanged", si.dampening_state(good, 0.62)["factor_in_use"] == 0.62 and not si.dampening_state(good, 0.62)["boost_withheld"])
check("agreement within the tolerance", si.dampening_state(good, 0.93)["model_matches_scored"] is True and si.dampening_state(good, 0.8)["model_matches_scored"] is False)
check("NaN, bool and negative model ratios are no model", all(si.dampening_state(good, x)["state"] == si.S_NO_MODEL for x in (float("nan"), True, -0.2, "0.7")))
check("the primary input is named", si.dampening_state(good, 0.9)["primary_input"] == "SOLCAST_AUTO_DAMPENED")
check("the factor in use equals the intent layer's HA-124 rule (the model ratio capped at 1.00, two decimals)",
      all(si.dampening_state(good, r)["factor_in_use"] == round(min(1.0, r), 2) for r in (0.1, 0.333, 0.5, 0.999, 1.0, 1.7, 3.0)))

# ---------------------------------------------------------------- [4] season_check
print("[4] season_check")


def sc(call, delta):
    return si.season_check(call, {"trend": None if delta is None else {"delta": delta}})


check("leaf drop with a rising ratio is CONSISTENT", sc("LEAF_DROP_OR_CLEARING", 0.12)["state"] == si.C_CONSISTENT)
check("leaf drop with a falling ratio is INCONSISTENT", sc("LEAF_DROP_OR_CLEARING", -0.1)["state"] == si.C_INCONSISTENT)
check("leaf drop with a flat ratio is INCONSISTENT (not a pass)", sc("LEAF_DROP_OR_CLEARING", 0.01)["state"] == si.C_INCONSISTENT)
check("new shading with a falling ratio is CONSISTENT", sc("NEW_SHADING", -0.07)["state"] == si.C_CONSISTENT)
check("new shading with a rising ratio is INCONSISTENT", sc("NEW_SHADING", 0.2)["state"] == si.C_INCONSISTENT)
check("no change with a flat ratio is CONSISTENT", sc("NO_CHANGE", 0.04)["state"] == si.C_CONSISTENT and sc("NO_CHANGE", -0.1)["state"] == si.C_CONSISTENT)
check("no change with a moving ratio is INCONSISTENT", sc("NO_CHANGE", 0.25)["state"] == si.C_INCONSISTENT)
check("the trend tolerance edge is inclusive", sc("LEAF_DROP_OR_CLEARING", 0.05)["state"] == si.C_CONSISTENT)
check("INSUFFICIENT_DATA, no call, an unknown call and no trend are NOT_ASSESSED",
      all(x["state"] == si.C_NOT_ASSESSED for x in (sc("INSUFFICIENT_DATA", 0.3), sc(None, 0.3), sc("SOMETHING", 0.3), sc("NEW_SHADING", None),
                                                  si.season_check("NEW_SHADING", {}), si.season_check("NEW_SHADING", None))))
check("the season check never changes a factor", all(sc(c, 0.1)["changes_factor"] is False for c in si.SHADE_CALLS))
check("the shade calls are the shade model's own verdicts", tuple(shade.PAIRED_VERDICTS) == si.SHADE_CALLS, str(shade.PAIRED_VERDICTS))
check("a NaN trend is not assessed", sc("NEW_SHADING", float("nan"))["state"] == si.C_NOT_ASSESSED)

# ---------------------------------------------------------------- [5] cross-check against PvModel
print("[5] cross-check against the real PvModel")
CFG = SiteConfig(tz="UTC")
base = date(2030, 3, 20)
recs = []
actual_by_day = {}
for k in range(1, 15):
    day = base - timedelta(days=k)
    total = 8.0 + 0.37 * ((k * 5) % 7)
    actual_by_day[day] = total
    for h in range(24):
        recs.append(HourRecord(start=ts(__import__("datetime").datetime(day.year, day.month, day.day, h, tzinfo=__import__("datetime").timezone.utc)),
                               e={"pv": total / 24.0}))
hist = History(recs)
fsrc = {base - timedelta(days=k): 12.0 + 0.5 * ((k * 3) % 5) for k in range(1, 15)}
model = pv.PvModel(hist, CFG, {"s1": fsrc})
mr, mn = model.ratio("s1", base)
rows7 = si.score_days(fsrc, {d: model.actual(d) for d in fsrc}, days=days(7, end=base))
rs7 = [r["ratio"] for r in rows7 if r["scored"]]
check("the model had seven pairs", mn == 7 and len(rs7) == 7, f"{mn} {len(rs7)}")
check("PvModel.ratio equals the median of the scored ratios over the same seven days", abs(mr - stats.median(rs7)) < 0.0011, f"{mr} vs {stats.median(rs7)}")
blk = si.build_block({"s1": fsrc}, {d: model.actual(d) for d in fsrc}, asof=base, model_ratios={"s1": (mr, mn)}, window_days=7)
b1 = blk["sources"][0]
check("the block's factor in use is the model ratio capped at 1.00", b1["dampening"]["factor_in_use"] == round(min(1.0, mr), 2))
check("the block's scored median matches the model's ratio", b1["dampening"]["model_matches_scored"] is True)
check("the scoring constants are the model's own", si.MIN_FORECAST_KWH == pv.MIN_FORECAST_KWH == 1.0 and si.RATIO_MIN_PAIRS == pv.RATIO_MIN_PAIRS == 5)

# ---------------------------------------------------------------- [6] build_block
print("[6] build_block")
many = {f"src_{i}": {d: 10.0 + (i + j) % 3 for j, d in enumerate(days(14))} for i in range(6)}
act = {d: 7.0 + (j % 5) for j, d in enumerate(days(14))}
bb = si.build_block(many, act, asof=D0, model_ratios={"src_0": (0.7, 7)}, curtailed={days(14)[3]}, shade_call="NEW_SHADING")
check("at most MAX_SOURCES sources, sorted by label", [s["source"] for s in bb["sources"]] == [f"src_{i}" for i in range(si.MAX_SOURCES)])
check("the block is bounded", len(json.dumps(bb, separators=(",", ":"), sort_keys=True).encode()) <= si.MAX_BYTES)
check("status OK, nothing is changed, the gate is held", bb["status"] == "OK" and bb["changes_nothing"] is True and bb["read_only"] is True and bb["pv_skill_gate"] == "HELD")
check("the block is JSON-safe", json.dumps(bb, allow_nan=False) != "")
big = si.build_block({f"s{i}": {d: 10.0 for d in days(14)} for i in range(4)}, {d: 9.0 for d in days(14)}, asof=D0)
tot = sum(len(s["days"]) for s in big["sources"])
check("a block that would be too large drops the oldest day rows and says so, the summaries stay",
      (big["truncated"] is True and tot < 4 * 14 and all(s["summary"]["n_used"] == 14 for s in big["sources"])) or (big["truncated"] is False and tot == 56))
check("without a model ratio the state is NO_MODEL", si.build_block({"a": {d: 10.0 for d in days(14)}}, {d: 9.0 for d in days(14)}, asof=D0)["sources"][0]["dampening"]["state"] == si.S_NO_MODEL)
for label, args, status, reason in (
        ("asof not a date", ({"a": {}}, {}), "ERROR", "BAD_INPUT"),
        ("no source", ({}, {}), "NO_DATA", "NO_FORECAST_SOURCE"),
        ("forecasts not a mapping", ([1, 2], {}), "ERROR", "BAD_INPUT"),
):
    out = si.build_block(args[0], args[1], asof=("x" if label == "asof not a date" else D0))
    check(f"{label}: a small block with a constant reason", out["status"] == status and out["reason"] == reason and out["sources"] == [])
check("a source that is not a mapping is skipped; none left is NO_DATA", si.build_block({"a": 5}, {}, asof=D0)["status"] == "NO_DATA")
check("a hostile model ratio mapping cannot raise", si.build_block({"a": {d: 10.0 for d in days(14)}}, {d: 9.0 for d in days(14)}, asof=D0,
                                                                   model_ratios={"a": "zzz"})["status"] == "OK")
check("hostile curtailed argument is ignored", si.build_block({"a": {d: 10.0 for d in days(14)}}, {d: 9.0 for d in days(14)}, asof=D0, curtailed=5)["status"] == "OK")
one = ({"a": {d: 10.0 for d in days(14)}}, {d: 9.0 for d in days(14)})
unk = si.build_block(*one, asof=D0, curtailment_known=False)
check("curtailment_known is True by default and False when the caller says it cannot tell",
      bb["curtailment_known"] is True and unk["curtailment_known"] is False and si.build_block(*one, asof=D0, curtailment_known="yes")["curtailment_known"] is False)
check("the small blocks carry the flag too", si.build_block({}, {}, asof=D0, curtailment_known=False)["curtailment_known"] is False
      and si.build_block({"a": {}}, {}, asof="x")["curtailment_known"] is True)
check("the text report says curtailment is not known only when it is not",
      "curtailment is NOT known" in si.render_text(unk) and "curtailment is NOT known" not in si.render_text(bb))
check("a block read back without the flag (from a download made before the flag existed) is not claimed to lack the knowledge",
      "curtailment is NOT known" not in si.render_text({k: v for k, v in bb.items() if k != "curtailment_known"}))
text = si.render_text(bb)
check("the text report names the gate and the factor", "PV skill gate HELD" in text and "factor in use 0.7" in text, text[:200])
check("the text report of something else is refused politely", si.render_text({"schema": "x"}) == "not a solar input block" and si.render_text(None) == "not a solar input block")
check("the report of a small block names the reason", "NO_FORECAST_SOURCE" in si.render_text(si.build_block({}, {}, asof=D0)))

# ---------------------------------------------------------------- [7] nothing is applied
print("[7] nothing is applied")
before = (copy.deepcopy(many), copy.deepcopy(act))
a1, a2 = si.build_block(many, act, asof=D0), si.build_block(many, act, asof=D0)
check("deterministic and the inputs are unchanged", a1 == a2 and (many, act) == before)
src_path = ROOT / "intelligence" / "solar_input.py"
tree = ast.parse(src_path.read_text(encoding="utf-8"))
bad_imp = [n.names[0].name if isinstance(n, ast.Import) else n.module for n in ast.walk(tree)
           if isinstance(n, (ast.Import, ast.ImportFrom)) and (n.names[0].name if isinstance(n, ast.Import) else (n.module or "")).split(".")[0]
           in ("os", "sys", "socket", "http", "urllib", "subprocess", "sqlite3", "pathlib", "requests", "homeassistant", "shutil", "datetime_now")]
check("it imports no os, network, process, database or Home Assistant module", not bad_imp, str(bad_imp))
low = src_path.read_text(encoding="utf-8").lower()
check("it carries no control vocabulary", not any(w in low for w in ("write_register", "modbus", "call_service", "mqtt", "api/services", "esphome.", "set_value")))
check("it reads no clock (no now() or today())", "datetime.now" not in low and ".today(" not in low and "time.time" not in low)
check("the PV skill gate constant is HELD and the factor cap is 1.00", si.PV_SKILL_GATE == "HELD" and si.FACTOR_CAP == 1.0)
check("the module is plain ASCII", all(ord(c) < 128 for c in src_path.read_text(encoding="utf-8")))

print("")
if FAILURES:
    print(f"{len(FAILURES)} check(s) FAILED in the solar input suite:")
    for f_ in FAILURES:
        print("  -", f_)
    sys.exit(1)
print("all solar input checks passed")
