#!/usr/bin/env python3
"""runtime/store.py's solar notebook (work items D2 and D13). SYNTHETIC values only.

  * the notebook is its own file under state/ (solar_record.sqlite3); nothing else changes, nothing is created above state/, a closed store
    refuses every write, and a failing write is a result {"ok": False, "error": <code or class name>}, never an exception
  * forecasts as issued, the 5-minute record and the would-have-dumped log round-trip through the store and the read-only readers
  * the readers never create or alter a file; with no notebook they return nothing
  * only runtime/solar_coord.py calls the notebook methods (the coordination, behind its switch, default OFF)
Plain script; exits 1 on any failure. Temporary directories are created and removed by this suite.
"""

from __future__ import annotations

import json
import sys
import tempfile
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

TESTS = Path(__file__).resolve().parent
REPO = TESTS.parents[2]
sys.path.insert(0, str(REPO))
sys.path.insert(1, str(TESTS))
sys.path.insert(2, str(REPO / "intelligence" / "tests"))

import _harness as H  # noqa: E402

FAILURES: list[str] = []


def check(name: str, condition: bool, detail: str = "") -> None:
    if condition:
        print(f"  PASS  {name}")
    else:
        FAILURES.append(name)
        print(f"  FAIL  {name}" + (f" - {detail}" if detail else ""))


from custom_components.ecco_intelligence.runtime import store as S  # noqa: E402
from intelligence import solar_record as sr  # noqa: E402
from intelligence import would_dump as wd  # noqa: E402

UTC = timezone.utc
NOW = datetime(2030, 6, 11, 20, 0, tzinfo=UTC)
DAY = date(2030, 6, 12)


def make_store(tmp: Path) -> S.RuntimeStateStore:
    root = tmp / "ecco" / "intelligence"
    root.mkdir(parents=True)
    st = S.RuntimeStateStore(str(tmp))
    ok, why = st.try_open()
    assert ok, why
    return st


def tree(root: Path) -> dict:
    return {p.relative_to(root).as_posix(): p.stat().st_size for p in sorted(root.rglob("*")) if p.is_file()}


print("== the notebook is its own file")
with tempfile.TemporaryDirectory() as d:
    tmp = Path(d)
    st = make_store(tmp)
    before = tree(tmp)
    check("the notebook file does not exist until the first write", not (st.root / S.SOLAR_RECORD_FILE).exists())
    check("a read with no notebook gives nothing and creates nothing", st.would_dump_rows(DAY, DAY + timedelta(days=1)) == [] and st.solar_5min_rows(NOW, NOW + timedelta(hours=1)) == []
          and st.forecast_issued_as_of("solcast", DAY, NOW) is None and tree(tmp) == before)
    rows, bad = sr.parse_wh_period({"2030-06-12T07:00:00+01:00": 1500, "2030-06-12T08:00:00+01:00": 2500}, "Europe/London")
    r = st.record_forecast_issue(NOW, "forecast_solar", rows)
    check("a forecast as issued is stored (two hours is a part day: its hours are kept, and it is reported as partial, with no day total)",
          r["ok"] is True and r["result"] == {"hours": 2, "days": 1, "partial_days": ["2030-06-12"]}, str(r))
    after = tree(tmp)
    new = {k for k in after if k not in before}
    check("only the notebook file is new (and its journal while open); the scorecard and the meta file are untouched",
          new <= {f"ecco/intelligence/state/{S.SOLAR_RECORD_FILE}"} and all(after[k] == before[k] for k in before), str(sorted(new)))
    got = st.forecast_issued_as_of("forecast_solar", DAY, NOW + timedelta(hours=10))
    check("the forecast as issued reads back", got is not None and [g["kwh"] for g in got] == [1.5, 2.5] and got[0]["issued_utc"] == "2030-06-11T20:00:00Z")
    check("a later reader never sees a forecast issued after its time", st.forecast_issued_as_of("forecast_solar", DAY, NOW - timedelta(hours=1)) is None)
    r = st.record_solar_sample(NOW, pv_w=3000.0, house_w=500.0, soc_pct=60.0)
    r2 = st.record_solar_sample(NOW + timedelta(minutes=1), pv_w=3600.0)
    b = st.solar_5min_rows(NOW, NOW + timedelta(minutes=5))
    check("the 5-minute record folds readings into a bucket mean", r["ok"] and r2["ok"] and len(b) == 1 and b[0]["pv_w"] == 3300.0 and b[0]["pv_n"] == 2, str(b))
    rec = wd.build_record(wd.WouldDumpInputs(day=DAY, asof_utc=NOW), None)
    w1 = st.record_would_dump(rec, NOW)
    w2 = st.record_would_dump(rec, NOW + timedelta(minutes=1))
    check("the would-have-dumped record is stored once a day", w1["ok"] and w1["result"] is True and w2["ok"] and w2["result"] is False)
    g = st.record_would_dump_grade(DAY, wd.grade_record(rec, wd.ActualDay(day=DAY, wasted_solar_kwh=0.0)), NOW + timedelta(days=1))
    rows_ = st.would_dump_rows(DAY, DAY + timedelta(days=1))
    check("the grade is attached and the row reads back", g["ok"] and len(rows_) == 1 and rows_[0]["grade"] == wd.G_CORRECT_NO and rows_[0]["first_blocker"] == wd.BLOCKER_MODEL_NOT_RUN)
    check("a bad record is a refused result with a fixed code, never an exception", st.record_would_dump({"x": 1}, NOW) == {"ok": False, "error": "RECORD_INVALID"}
          and st.record_solar_sample(NOW, pv_w=-1.0) == {"ok": False, "error": "VALUE_INVALID"}
          and st.record_forecast_issue(NOW, "Bad Name", rows) == {"ok": False, "error": "SOURCE_NAME_INVALID"})
    size = (st.root / S.SOLAR_RECORD_FILE).stat().st_size
    ro = st.would_dump_rows(DAY, DAY + timedelta(days=1))
    check("the readers do not write (the file is unchanged by reading)", (st.root / S.SOLAR_RECORD_FILE).stat().st_size == size and ro == rows_)
    n = st.enforce_solar_retention(NOW + timedelta(days=2000))
    check("retention removes old forecast and 5-minute rows only", n["ok"] and n["result"] > 0 and st.solar_5min_rows(NOW, NOW + timedelta(hours=1)) == []
          and len(st.would_dump_rows(DAY, DAY + timedelta(days=1))) == 1)
    scorecard_before = (st.root / S.SCORECARD_FILE).stat().st_size
    st.close()
    check("a closed store refuses every notebook write", all(x == {"ok": False, "error": "closed"} for x in (
        st.record_solar_sample(NOW, pv_w=1.0), st.record_forecast_issue(NOW, "solcast", rows), st.record_would_dump(rec, NOW), st.enforce_solar_retention(NOW))))
    check("the scorecard file was never touched by the notebook", (st.root / S.SCORECARD_FILE).stat().st_size == scorecard_before)

print("== a notebook of another shape is refused, never altered")
with tempfile.TemporaryDirectory() as d:
    tmp = Path(d)
    st = make_store(tmp)
    import sqlite3
    con = sqlite3.connect(str(st.root / S.SOLAR_RECORD_FILE))
    con.execute("CREATE TABLE solar_5min (x INTEGER)")
    con.commit()
    con.close()
    check("a table of that name with other columns gives TABLE_INCOMPATIBLE", st.record_solar_sample(NOW, pv_w=1.0) == {"ok": False, "error": "TABLE_INCOMPATIBLE"})
    con = sqlite3.connect(str(st.root / S.SOLAR_RECORD_FILE))
    check("and it is left as it was", [r[1] for r in con.execute("PRAGMA table_info(solar_5min)").fetchall()] == ["x"])
    con.close()

print("== only the coordination module calls the notebook")
integration = [p for p in (REPO / "custom_components" / "ecco_intelligence").rglob("*.py") if "tests" not in p.parts and p.name != "store.py"]
callers = [p.name for p in integration if any(w in p.read_text(encoding="utf-8") for w in (".record_forecast_issue(", ".record_solar_sample(", ".record_would_dump("))]
check("no integration module other than store.py and solar_coord.py mentions the notebook methods", callers == ["solar_coord.py"], str(callers))


print()
if FAILURES:
    print(f"{len(FAILURES)} FAILED: " + "; ".join(FAILURES))
    sys.exit(1)
print("ALL PASSED")
