#!/usr/bin/env python3
"""Offline PV forecast bake-off tool (intelligence/tools/pv_bakeoff.py). SYNTHETIC data only (fictional numbers, a fictional autumn).

  [1] the input table: valid tables parse; every kind of bad input is refused (bool, NaN, infinity, negative, duplicate or bad date,
      unknown key, wrong schema, too many days or sources)
  [2] each method against hand-computed numbers: raw, ratio7 (median, clip, window, look-back, the 5-pair minimum), the floor variants
      (a day that gave 3.6 of 37.5 kWh), the bright/dull split and its fallback, recent_avg, the three shrunk weights
  [3] NO LEAKAGE: tampering with the day being predicted, or with any later day, changes none of its predictions; a spy method sees only
      earlier days; tampering with every unseen (held-out) day changes nothing chosen or scored before the cut-off; the lag option
      (--lag-days 1) also hides the day before the target (a forecast made before that day is complete)
  [4] the choice is made on the earlier days only and the held-out days only confirm it (a world whose best method flips at the cut-off);
      the warning that the chosen method is WORSE on the unseen days (do not switch) is pinned on a table built for it, and the bias,
      rmse and worst-day figures on a table computed by hand
  [5] curtailed days are dropped completely (not scored, not used to train another day)
  [6] synthetic worlds: a skilled source, a source with no skill, the flip; the report is deterministic and JSON-clean
  [7] the command line (standard input, exit codes, no file written on a bad path) and the table builder for an exported history
  [8] the tool imports nothing that can reach a network or run a program and opens exactly one file for writing
  [9] mutation: mutants of the tool applied in memory, each must be caught by the checks above
  [10] the tool's ratio7 is the engine's: its constants equal those of intelligence/pv.py and, on a table built from a synthetic
      history, every ratio7 prediction equals the raw forecast times PvModel.ratio (so a later change of pv.py cannot leave the
      bake-off comparing against a method the engine no longer uses)
"""

from __future__ import annotations

import ast
import contextlib
import io
import json
import math
import random
import sys
import types
from datetime import date, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

TOOL_PATH = ROOT / "intelligence" / "tools" / "pv_bakeoff.py"
FAILURES: list[str] = []


def check(name: str, condition: bool, detail: str = "") -> None:
    if condition:
        print(f"  PASS  {name}")
    else:
        FAILURES.append(name)
        print(f"  FAIL  {name}" + (f" - {detail}" if detail else ""))


def load_tool(source: str, name: str) -> types.ModuleType:
    mod = types.ModuleType(name)
    mod.__file__ = str(TOOL_PATH)
    sys.modules[name] = mod
    exec(compile(source, str(TOOL_PATH), "exec"), mod.__dict__)
    return mod


SOURCE = TOOL_PATH.read_text(encoding="utf-8")
REAL = load_tool(SOURCE, "pv_bakeoff_under_test")

START = date(2026, 10, 1)
CUT = date(2026, 11, 13)                  # START + 43 days: the default cut-off
CUT_I = (CUT - START).days


def day(i: int) -> date:
    return START + timedelta(days=i)


def table(M, rows: list[tuple]) -> list:
    """rows: (index, actual or None, {source: forecast}) or (index, actual, forecasts, curtailed); returns parsed Days."""
    out = []
    for r in rows:
        i, a, f = r[0], r[1], r[2]
        d = {"date": day(i).isoformat(), "actual_kwh": a, "forecasts": f}
        if len(r) > 3:
            d["curtailed"] = r[3]
        out.append(d)
    return M.parse_days({"schema": M.SCHEMA, "days": out})


def world(M, seed: int, kind: str, n: int = 60) -> list:
    """kind: 'skilled' (the forecast is the measured total times a constant bias 1.4), 'noskill' (a narrow band of measured totals, a
    forecast that has nothing to do with them), 'flip' (skilled up to the cut-off, no skill after it)."""
    rnd = random.Random(seed)
    rows = []
    for i in range(n):
        k = kind if kind != "flip" else ("skilled" if i <= CUT_I else "noskill")
        if k == "skilled":
            a = max(0.5, rnd.choice((4.0, 6.0, 9.0, 14.0, 20.0, 26.0)) * (1 + 0.04 * rnd.gauss(0, 1)))
            f = max(1.0, a * 1.4 * (1 + 0.05 * rnd.gauss(0, 1)))
        else:
            a = max(0.5, 7.5 + 0.8 * rnd.gauss(0, 1))
            f = rnd.uniform(5.0, 30.0)
        rows.append((i, a, {"src": f}))
    return table(M, rows)


def ctx(M, target: int, raw: float, pairs: list[tuple[int, float, float]], source: str = "src", extra=()):
    """A method context: `pairs` = (day index, forecast, actual) of earlier days; `extra` = more (index, actual, forecast) rows."""
    past = tuple(M.Day(day(i), a, {source: f}) for i, f, a in pairs)
    return M.Ctx(day(target), source, raw, past)


def close(a, b, tol=1e-9) -> bool:
    return a is not None and abs(a - b) <= tol


# ---------------------------------------------------------------------------------------------------------------------
def sec_input(M) -> None:
    print("== [1] the input table")
    ok = {"schema": M.SCHEMA, "days": [{"date": "2026-11-12", "actual_kwh": 3.6, "forecasts": {"a": 37.5, "b": None}},
                                       {"date": "2026-11-11", "actual_kwh": None, "forecasts": {}, "curtailed": True}]}
    days = M.parse_days(ok)
    check("a valid table parses and is sorted by date", [d.date.isoformat() for d in days] == ["2026-11-11", "2026-11-12"])
    check("null actual, null forecast and the curtailed flag survive", days[0].actual is None and days[0].curtailed is True and
          days[1].forecasts == {"a": 37.5, "b": None} and days[1].curtailed is False)

    def bad(name: str, obj) -> None:
        try:
            M.parse_days(obj)
            check(f"refused: {name}", False, "accepted")
        except ValueError:
            check(f"refused: {name}", True)

    def with_day(**kw):
        d = {"date": "2026-11-12", "actual_kwh": 3.0, "forecasts": {"a": 5.0}}
        d.update(kw)
        return {"schema": M.SCHEMA, "days": [d]}

    bad("not an object", [])
    bad("wrong schema", {"schema": "x", "days": ok["days"]})
    bad("missing schema key", {"days": ok["days"]})
    bad("an extra top-level key", {"schema": M.SCHEMA, "days": ok["days"], "note": 1})
    bad("empty days", {"schema": M.SCHEMA, "days": []})
    bad("days not a list", {"schema": M.SCHEMA, "days": {}})
    bad("an unknown key in a day", with_day(extra=1))
    bad("a day without forecasts", {"schema": M.SCHEMA, "days": [{"date": "2026-11-12", "actual_kwh": 1.0}]})
    bad("a bad date", with_day(date="12/11/2026"))
    bad("a date that is not text", with_day(date=20261112))
    bad("a boolean actual", with_day(actual_kwh=True))
    bad("a text actual", with_day(actual_kwh="3"))
    bad("a NaN actual", with_day(actual_kwh=float("nan")))
    bad("an infinite actual", with_day(actual_kwh=float("inf")))
    bad("a negative actual", with_day(actual_kwh=-0.1))
    bad("a negative forecast", with_day(forecasts={"a": -1.0}))
    bad("a NaN forecast", with_day(forecasts={"a": float("nan")}))
    bad("forecasts not an object", with_day(forecasts=[1.0]))
    bad("an empty source name", with_day(forecasts={"": 1.0}))
    bad("curtailed not a boolean", with_day(curtailed=1))
    dup = with_day()
    dup["days"].append(dict(dup["days"][0]))
    bad("a duplicated date", dup)
    many = {"schema": M.SCHEMA, "days": [{"date": (date(2000, 1, 1) + timedelta(days=i)).isoformat(), "actual_kwh": 1.0, "forecasts": {}}
                                         for i in range(M.MAX_DAYS + 1)]}
    bad(f"more than {M.MAX_DAYS} days", many)
    bad(f"more than {M.MAX_SOURCES} sources", with_day(forecasts={f"s{i}": 1.0 for i in range(M.MAX_SOURCES + 1)}))
    check("zero kWh is a valid actual and a valid forecast",
          M.parse_days(with_day(actual_kwh=0, forecasts={"a": 0}))[0].actual == 0.0)


def sec_methods(M) -> None:
    print("== [2] the methods against hand-computed numbers")
    ACT7 = (8.0, 12.0, 6.0, 9.0, 16.0, 5.0, 7.0)                                                 # ratios .8 1.2 .6 .9 1.6 .5 .7
    base = [(i, 10.0, a) for i, a in zip(range(1, 8), ACT7)]
    c = ctx(M, 8, 20.0, base)
    check("raw is the forecast", M.m_raw(c) == 20.0)
    check("ratio7 is raw x the median ratio (0.8, the mean would be 0.9: 20 -> 16)", close(M.m_ratio7(c), 16.0), str(M.m_ratio7(c)))
    check("recent_avg is the mean of the 7 measured totals (9.0)", close(M.m_recent_avg(c), 9.0), str(M.m_recent_avg(c)))
    check("shrunk25 / 50 / 75 mix ratio7 and recent_avg (10.75 / 12.5 / 14.25)",
          close(M.METHODS["shrunk25"](c), 10.75) and close(M.METHODS["shrunk50"](c), 12.5) and close(M.METHODS["shrunk75"](c), 14.25))
    check("with no floor in play the floor variants equal ratio7", close(M.m_ratio7_nofloor(c), 16.0) and close(M.m_ratio7_floor25(c), 16.0))
    check("the method list is the documented one", list(M.METHODS) ==
          ["raw", "ratio7", "ratio7_nofloor", "ratio7_floor25", "ratio_split", "recent_avg", "shrunk25", "shrunk50", "shrunk75"])
    # window: only the 7 most recent usable pairs count (an old crazy day is ignored); older than 14 calendar days is ignored too
    old_inside = [(2, 10.0, 90.0)] + [(i, 10.0, a) for i, a in zip(range(3, 10), ACT7)]
    c2 = ctx(M, 10, 20.0, old_inside)
    check("an eighth, older day does not move ratio7 or recent_avg (window of 7)", close(M.m_ratio7(c2), 16.0) and close(M.m_recent_avg(c2), 9.0))
    edge = [(i, 10.0, a) for i, a in zip(range(6, 11), ACT7)]
    check("pairs older than 14 calendar days are not used (day 6 is 15 days before day 21: four pairs, no prediction)",
          M.m_ratio7(ctx(M, 21, 20.0, edge)) is None and M.m_recent_avg(ctx(M, 21, 20.0, edge)) is None)
    check("exactly 14 calendar days back still counts (day 6 before day 20: five pairs)",
          M.m_ratio7(ctx(M, 20, 20.0, edge)) is not None and M.m_recent_avg(ctx(M, 20, 20.0, edge)) is not None)
    check("a later day in the past list is never used (day 20 itself and day 25 do not count)",
          M.m_ratio7(ctx(M, 20, 20.0, edge[:4] + [(20, 10.0, 5.0), (25, 10.0, 5.0)])) is None)
    check("four usable pairs: no prediction from ratio7 or recent_avg; raw still answers",
          M.m_ratio7(ctx(M, 8, 20.0, base[:4])) is None and M.m_recent_avg(ctx(M, 8, 20.0, base[:4])) is None and
          M.m_raw(ctx(M, 8, 20.0, base[:4])) == 20.0 and M.METHODS["shrunk50"](ctx(M, 8, 20.0, base[:4])) is None)
    check("five usable pairs are enough", M.m_ratio7(ctx(M, 8, 20.0, base[:5])) is not None)
    tiny = [(-2, 0.99, 5.0), (-1, 0.5, 5.0)] + base[:4]
    check("a pair whose forecast is below 1 kWh is not a pair (4 real pairs: no prediction)", M.m_ratio7(ctx(M, 8, 20.0, tiny)) is None)
    check("... but its measured total still counts for recent_avg", M.m_recent_avg(ctx(M, 8, 20.0, tiny)) is not None)
    # the floor: 12 Nov gave 3.6 of 37.5 kWh = 0.096
    low = [(i, 37.5, 3.6) for i in range(1, 5)] + [(i, 10.0, 10.0) for i in range(5, 8)]
    c3 = ctx(M, 8, 30.0, low)
    check("ratio7 floors a ratio of 0.096 at 0.10 (30 -> 3.0)", close(M.m_ratio7(c3), 3.0), str(M.m_ratio7(c3)))
    check("ratio7_nofloor keeps 0.096 (30 -> 2.88)", close(M.m_ratio7_nofloor(c3), 30.0 * 3.6 / 37.5), str(M.m_ratio7_nofloor(c3)))
    check("ratio7_floor25 floors at 0.25 (30 -> 7.5)", close(M.m_ratio7_floor25(c3), 7.5), str(M.m_ratio7_floor25(c3)))
    high = [(i, 10.0, 50.0) for i in range(1, 8)]
    check("the upper clip is 3.0 (20 -> 60)", close(M.m_ratio7(ctx(M, 8, 20.0, high)), 60.0))
    # split ratio: dull forecast days and bright forecast days have their own ratios
    f = (4.0, 6.0, 8.0, 20.0, 22.0, 24.0, 26.0)
    rt = (0.5, 0.5, 0.5, 1.0, 1.0, 1.0, 1.0)
    sp = [(i + 1, fi, fi * ri) for i, (fi, ri) in enumerate(zip(f, rt))]
    check("ratio_split: a bright forecast day uses the bright ratio (30 -> 30)", close(M.m_ratio_split(ctx(M, 8, 30.0, sp)), 30.0))
    check("ratio_split: a dull forecast day uses the dull ratio (5 -> 2.5)", close(M.m_ratio_split(ctx(M, 8, 5.0, sp)), 2.5))
    check("ratio7 on the same pairs uses their one median (30 -> 30, 5 -> 5)",
          close(M.m_ratio7(ctx(M, 8, 30.0, sp)), 30.0) and close(M.m_ratio7(ctx(M, 8, 5.0, sp)), 5.0))
    f5 = (10.0, 12.0, 14.0, 16.0, 18.0)
    r5 = (0.5, 0.5, 1.0, 1.0, 1.0)
    sp5 = [(i + 1, fi, fi * ri) for i, (fi, ri) in enumerate(zip(f5, r5))]
    check("ratio_split falls back to the single ratio when fewer than 3 days of its kind exist (6 -> 6, not 3)",
          close(M.m_ratio_split(ctx(M, 8, 6.0, sp5)), 6.0), str(M.m_ratio_split(ctx(M, 8, 6.0, sp5))))
    check("ratio_split needs 5 usable pairs", M.m_ratio_split(ctx(M, 8, 6.0, sp5[:4])) is None)


def rows_of(rep: dict, src: str = "src") -> list:
    return rep["sources"][src]["rows"]


def preds_by_date(rep: dict, src: str = "src") -> dict:
    return {r["date"]: r["pred"] for r in rows_of(rep, src)}


def sec_leak(M) -> None:
    print("== [3] no leakage")
    base = world(M, 11, "skilled")
    rep0 = M.run_bakeoff(base, CUT)
    p0 = preds_by_date(rep0)
    check("the base run scores days and every method answered on each", len(p0) >= 30 and all(len(v) == len(M.METHODS) for v in p0.values()),
          str(len(p0)))
    # tamper with day T (its measured total and its forecast's neighbours) and with everything after it
    for t in (30, 40, 50):
        tampered = []
        for d in base:
            i = (d.date - START).days
            if i == t:
                tampered.append(M.Day(d.date, 12345.0, d.forecasts, d.curtailed))           # the target's own measured total
            elif i > t:
                tampered.append(M.Day(d.date, 777.0, {k: 555.0 for k in d.forecasts}, d.curtailed))   # every later day
            else:
                tampered.append(d)
        p1 = preds_by_date(M.run_bakeoff(tampered, CUT))
        upto = [k for k in p0 if k <= day(t).isoformat()]
        same = all(p0[k] == p1.get(k) for k in upto)
        check(f"day {t}: its predictions and every earlier day's are unchanged when its own total and all later days are tampered with",
              len(upto) > 5 and same)
        after = [k for k in p0 if k > day(t).isoformat() and k in p1]
        check(f"day {t}: the tamper is effective (some later prediction does change)", any(p0[k] != p1[k] for k in after))
    # a spy method sees only days strictly before the target
    seen = {"calls": 0, "bad": 0, "dates": set()}

    def spy(c):
        seen["calls"] += 1
        if any(d.date >= c.target for d in c.past) or list(c.past) != sorted(c.past, key=lambda d: d.date):
            seen["bad"] += 1
        if any(d.curtailed for d in c.past):
            seen["bad"] += 1
        return c.raw
    M.run_bakeoff(table(M, [(i, 5.0 + i % 3, {"src": 6.0}, i == 12) for i in range(40)]), CUT, methods={"spy": spy})
    check("a spy method is called for every usable day and never sees the target day, a later day or a curtailed day",
          seen["calls"] == 39 and seen["bad"] == 0, str(seen))
    check("a method receives the target date, its source and that source's forecast and nothing about the target's measured total",
          set(M.Ctx.__dataclass_fields__) == {"target", "source", "raw", "past"})
    # tamper with EVERY held-out day: nothing before the cut-off, and nothing chosen, may change
    w = world(M, 12, "flip")
    r0 = M.run_bakeoff(w, CUT)
    t2 = [d if d.date <= CUT else M.Day(d.date, 4242.0, {k: 99.0 for k in d.forecasts}, False) for d in w]
    r1 = M.run_bakeoff(t2, CUT)
    e0, e1 = r0["sources"]["src"], r1["sources"]["src"]
    check("tampering with every unseen day leaves the scored days up to the cut-off byte-identical",
          [r for r in e0["rows"] if r["segment"] == "train"] == [r for r in e1["rows"] if r["segment"] == "train"] and e0["segments"]["train"] == e1["segments"]["train"])
    check("... and the method chosen on the earlier days is the same", e0["chosen_on_training"] == e1["chosen_on_training"] and
          e0["chosen_on_training"] is not None)
    check("... while the unseen-day scores do change (the tamper was real)", e0["segments"]["holdout"] != e1["segments"]["holdout"])
    check("a day on the cut-off itself is still training; the next day is unseen",
          all(r["segment"] == ("holdout" if r["date"] > CUT.isoformat() else "train") for r in e0["rows"]))


def sec_choice(M) -> None:
    print("== [4] the choice is made on the earlier days only")
    w = world(M, 21, "flip")
    e = M.run_bakeoff(w, CUT)["sources"]["src"]
    ch, best = e["chosen_on_training"], e["best_on_holdout_info_only"]
    check("the flip world: the method chosen before the cut-off is not the one that is best after it", ch != best, f"{ch} / {best}")
    ho = e["segments"]["holdout"]
    check("... and the held-out numbers show the chosen method scoring worse than the best one",
          ho[ch]["mae"] > ho[best]["mae"], f"{ho[ch]['mae']} vs {ho[best]['mae']}")
    tr = e["segments"]["train"]
    check("the chosen method has the lowest mean miss in the training segment (ties: the earlier name)",
          all(tr[ch]["mae"] <= tr[n]["mae"] for n in M.METHODS) and
          all(tr[n]["mae"] > tr[ch]["mae"] or list(M.METHODS).index(n) > list(M.METHODS).index(ch) for n in M.METHODS if n != ch))
    check("the verdict names the chosen method and warns (WORSE ... do not switch) exactly when the choice is not confirmed",
          ch in e["verdict"] and ho["_days"] >= M.MIN_HOLDOUT_SCORED and ("WORSE" in e["verdict"]) == (not e["confirmed"]) and
          ("do not switch" in e["verdict"]) == (not e["confirmed"]), e["verdict"])
    few = M.run_bakeoff(table(M, [(i, 5.0 + (i % 4), {"src": 7.0 + (i % 5)}) for i in range(12)]), CUT)["sources"]["src"]
    check("with too few scored days nothing is chosen and the verdict says so", few["chosen_on_training"] is None and "no method is chosen" in few["verdict"],
          few["verdict"])
    short_ho = M.run_bakeoff(table(M, [(i, 5.0 + (i % 4), {"src": 7.0 + (i % 5)}) for i in range(CUT_I + 4)]), CUT)["sources"]["src"]
    check("with fewer than 5 unseen days the choice is reported but not confirmed",
          short_ho["chosen_on_training"] is not None and short_ho["confirmed"] is False and "not confirmed" in short_ho["verdict"], short_ho["verdict"])
    ties = {"a": lambda c: 1.0, "b": lambda c: 1.0}
    t = M.run_bakeoff(table(M, [(i, 1.0, {"src": 2.0}) for i in range(30)]), CUT, methods=ties)["sources"]["src"]
    check("equal training scores: the earlier listed method is chosen", t["chosen_on_training"] == "a")
    try:
        M.run_bakeoff(world(M, 1, "skilled"), CUT, methods={"bad": lambda c: float("nan")})
        check("a method that returns NaN is refused", False, "accepted")
    except ValueError:
        check("a method that returns NaN is refused", True)
    w5 = world(M, 1, "skilled")
    for name, bad_days in (("an unsorted table", [w5[1], w5[0]] + w5[2:]), ("a table with a repeated date", [w5[0], w5[0]] + w5[1:])):
        try:
            M.run_bakeoff(bad_days, CUT)
            check(f"run_bakeoff refuses {name} (the 'strictly before' slice depends on the order)", False, "accepted")
        except ValueError:
            check(f"run_bakeoff refuses {name} (the 'strictly before' slice depends on the order)", True)
    try:
        M.run_bakeoff(world(M, 1, "skilled"), CUT, sources=["nope"])
        check("an unknown source name is refused", False, "accepted")
    except ValueError:
        check("an unknown source name is refused", True)


def sec_curtailed(M) -> None:
    print("== [5] curtailed days")
    rnd = random.Random(5)
    rows = [(i, 8.0 + 3.0 * math.sin(i / 3.0), {"src": 10.0 + rnd.uniform(0, 4)}) for i in range(50)]
    plain = [r for r in rows if r[0] != 25]
    flagged = [r for r in rows if r[0] != 25] + [(25, 0.2, {"src": 30.0}, True)]
    a = M.run_bakeoff(table(M, plain), CUT)
    b = M.run_bakeoff(table(M, flagged), CUT)
    check("a flagged day is counted as dropped and does not appear among the scored days",
          b["curtailed_dropped"] == 1 and a["curtailed_dropped"] == 0 and day(25).isoformat() not in preds_by_date(b))
    check("every other day scores exactly as if the flagged day were not in the table at all",
          rows_of(a) == rows_of(b) and a["sources"]["src"]["segments"] == b["sources"]["src"]["segments"])
    unflagged = M.run_bakeoff(table(M, [r for r in rows if r[0] != 25] + [(25, 0.2, {"src": 30.0})]), CUT)
    check("the same day unflagged WOULD change later predictions (the flag matters)", rows_of(unflagged) != rows_of(a))


def sec_worlds(M) -> None:
    print("== [6] synthetic worlds")
    for seed in (1, 2, 3, 4, 5):
        sk = M.run_bakeoff(world(M, seed, "skilled"), CUT)["sources"]["src"]
        ho = sk["segments"]["holdout"]
        check(f"skilled source (seed {seed}): ratio7 beats raw and recent_avg on the unseen days",
              ho["ratio7"]["mae"] < 0.5 * ho["raw"]["mae"] and ho["ratio7"]["mae"] < 0.5 * ho["recent_avg"]["mae"], str((ho["ratio7"]["mae"], ho["raw"]["mae"], ho["recent_avg"]["mae"])))
        check(f"skilled source (seed {seed}): the choice is neither raw nor recent_avg", sk["chosen_on_training"] not in ("raw", "recent_avg"), str(sk["chosen_on_training"]))
        ns = M.run_bakeoff(world(M, seed, "noskill"), CUT)["sources"]["src"]
        hn = ns["segments"]["holdout"]
        check(f"no-skill source (seed {seed}): recent_avg beats ratio7 and raw on the unseen days",
              hn["recent_avg"]["mae"] < 0.5 * hn["ratio7"]["mae"] and hn["recent_avg"]["mae"] < 0.5 * hn["raw"]["mae"])
        check(f"no-skill source (seed {seed}): the choice is recent_avg or a low-weight shrink and it is clearly better than the present method",
              ns["chosen_on_training"] in ("recent_avg", "shrunk25") and ns["clearly_better_than_current"] is True and ns["confirmed"] is True,
              f"{ns['chosen_on_training']} {ns['verdict']}")
        check(f"no-skill source (seed {seed}): the verdict says it is clearly better and that the sample is small", "clearly better" in ns["verdict"] and "hint" in ns["verdict"])
    two = table(M, [(i, 6.0 + (i % 5), {"s1": 8.0 + i % 3, "s2": 3.0 + i % 4}) for i in range(55)])
    rep = M.run_bakeoff(two, CUT)
    check("two sources are scored separately", sorted(rep["sources"]) == ["s1", "s2"] and rep["sources"]["s1"]["segments"] != rep["sources"]["s2"]["segments"])
    only = M.run_bakeoff(two, CUT, sources=["s2"])
    check("a source filter keeps only that source", list(only["sources"]) == ["s2"] and only["sources"]["s2"] == rep["sources"]["s2"])
    a, b = M.run_bakeoff(world(M, 7, "flip"), CUT), M.run_bakeoff(world(M, 7, "flip"), CUT)
    check("the report is deterministic", a == b and json.dumps(a, sort_keys=True) == json.dumps(b, sort_keys=True))
    json.dumps(a, allow_nan=False)
    check("the report is clean JSON (no NaN, no infinity)", True)
    txt = M.render_text(a)
    check("the text report names the cut-off, the chosen method, both segments and the information-only line",
          CUT.isoformat() in txt and a["sources"]["src"]["chosen_on_training"] in txt and "unseen days" in txt and "for information only" in txt)
    cur = a["sources"]["src"]["wins_vs_current"]["holdout"]
    check("wins against the present method are counted for every other method on the unseen days",
          set(cur) == set(M.METHODS) - {M.CURRENT_METHOD} and all(0 <= v <= a["sources"]["src"]["segments"]["holdout"]["_days"] for v in cur.values()))


class Stdin:
    def __init__(self, text: str):
        self.text = text

    def __enter__(self):
        self.saved = sys.stdin
        sys.stdin = io.StringIO(self.text)

    def __exit__(self, *exc):
        sys.stdin = self.saved


def cli(M, text: str, *args: str) -> tuple[int, str, str]:
    out, err = io.StringIO(), io.StringIO()
    with Stdin(text), contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        rc = M.main(list(args) if args else ["-"])
    return rc, out.getvalue(), err.getvalue()


def sec_cli(M) -> None:
    print("== [7] the command line and the table builder")
    w = world(M, 31, "skilled")
    js = json.dumps({"schema": M.SCHEMA, "days": [{"date": d.date.isoformat(), "actual_kwh": d.actual, "forecasts": dict(d.forecasts)} for d in w]})
    rc, out, err = cli(M, js, "-")
    check("a good table on standard input: exit 0 and the report on standard output", rc == 0 and "PV forecast bake-off" in out and "Chosen on the earlier days" in out, err)
    rc, out, err = cli(M, js, "-", "--holdout-after", "2026-11-20", "--source", "src")
    check("--holdout-after and --source are honoured", rc == 0 and "days after 2026-11-20 are unseen" in out, err)
    rc0, out0, err0 = cli(M, js, "-")
    rc1, out1, err1 = cli(M, js, "-", "--lag-days", "1")
    check("--lag-days defaults to 0 (the report says the complete day before may be used) and 1 is honoured and said in the report",
          rc0 == 0 and "complete total of the day before" in out0 and rc1 == 0 and "leaves out the day before the target" in out1
          and "complete total of the day before" not in out1, err0 + err1)
    rc2, out2, err2 = cli(M, js, "-", "--lag-days", "2")
    check("--lag-days 2 is refused: exit 2 and nothing on standard output", rc2 == 2 and out2 == "", f"{rc2} {out2[:60]!r}")
    for name, args, text in (("not JSON", ("-",), "{nope"), ("a bad table", ("-",), '{"schema": "x"}'), ("a bad cut-off date", ("-", "--holdout-after", "13/11"), js),
                             ("an unknown source", ("-", "--source", "zzz"), js), ("a missing file", ("no_such_folder_xyz/none.json",), ""),
                             ("an unknown option", ("-", "--nope"), js)):
        rc, out, err = cli(M, text, *args)
        check(f"exit 2 and nothing on standard output for {name}", rc == 2 and out == "", f"{rc} {out[:60]!r}")
    rc, out, err = cli(M, "", "--help")
    check("--help prints the usage and exits 0", rc == 0 and "--holdout-after" in out)
    rc, out, err = cli(M, js, "-", "--json-out", "no_such_folder_xyz/report.json")
    check("an unwritable --json-out path: exit 2, no file created", rc == 2 and not Path("no_such_folder_xyz").exists())
    # the table builder for an exported history
    from intelligence.config import SiteConfig
    from intelligence.pv import actual_pv_kwh
    from intelligence.synthetic import make_history
    cfg = SiteConfig(tz="Europe/London", pv_array_kwp=6.0, battery_capacity_kwh=24.0, max_grid_charge_kw=5.0)
    hist = make_history(START, 20, cfg, seed=3, level=0.5, clearness=1.0)
    fcs = {"src": {day(i): 10.0 + i for i in range(20)}, "other": {day(i): 4.0 for i in range(0, 20, 2)}}
    tab = M.table_from_history(hist, cfg, fcs, day(0), day(19), curtailed={day(5)})
    parsed = M.parse_days(tab)
    check("table_from_history builds a valid table: 20 days, measured totals from the history, the flag on the right day",
          len(parsed) == 20 and all(close(p.actual, actual_pv_kwh(hist, p.date, cfg.tz)) if p.actual is not None else actual_pv_kwh(hist, p.date, cfg.tz) is None
                                    for p in parsed) and [p.curtailed for p in parsed].count(True) == 1 and parsed[5].curtailed)
    check("... with the forecasts of each source and a missing one as null", parsed[3].forecasts == {"src": 13.0, "other": None} and parsed[4].forecasts["other"] == 4.0)
    check("... and the bake-off runs on it", M.run_bakeoff(parsed, CUT)["days_in_table"] == 20)
    for name, a, b in (("an empty range", day(5), day(4)), ("a range beyond MAX_DAYS", day(0), day(0) + timedelta(days=M.MAX_DAYS))):
        try:
            M.table_from_history(hist, cfg, fcs, a, b)
            check(f"table_from_history refuses {name}", False, "accepted")
        except ValueError:
            check(f"table_from_history refuses {name}", True)


def sec_hygiene(M) -> None:
    print("== [8] the tool cannot reach a network or run a program")
    tree = ast.parse(SOURCE)
    mods = set()
    for n in ast.walk(tree):
        if isinstance(n, ast.Import):
            mods |= {a.name.split(".")[0] for a in n.names}
        elif isinstance(n, ast.ImportFrom):
            mods.add((n.module or "").split(".")[0])
    allowed = {"__future__", "argparse", "json", "math", "statistics", "sys", "dataclasses", "datetime", "typing", "pathlib", "intelligence"}
    check("it imports only standard-library modules and the repository's own history helper", mods <= allowed, str(sorted(mods - allowed)))
    opens = [n for n in ast.walk(tree) if isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and n.func.id == "open"]
    writes = [n for n in opens if len(n.args) > 1 and isinstance(n.args[1], ast.Constant) and "w" in str(n.args[1].value)]
    check("it opens exactly one file for writing (the optional --json-out report)", len(writes) == 1 and len(opens) == 2, f"{len(writes)} of {len(opens)}")
    banned = {"socket", "urllib", "http", "subprocess", "os", "shutil", "requests", "ctypes"}
    check("no banned module is imported anywhere", not (mods & banned))


# ---------------------------------------------------------------------------------------------------------------------
class Rec:
    """Records into FAILURES (the real run) or into a private list (a mutant run)."""

    def __init__(self, sink: list | None):
        self.sink = sink

    def __call__(self, name: str, ok: bool, detail: str = "") -> None:
        if self.sink is None:
            check(name, ok, detail)
        elif not ok:
            self.sink.append(name)


MUTANTS = [
    ("the target day is among its own past days", "tuple(x for x in usable[:i] if (d.date - x.date).days > lag_days))",
     "tuple(x for x in usable[:i + 1] if (d.date - x.date).days >= lag_days))"),
    ("every day, later ones included, is past", "tuple(x for x in usable[:i] if (d.date - x.date).days > lag_days))", "tuple(usable))"),
    ("the lag setting is ignored", "if (d.date - x.date).days > lag_days))", "if (d.date - x.date).days > 0))"),
    ("a lag of two days is applied for lag 1", "if (d.date - x.date).days > lag_days))", "if (d.date - x.date).days > 2 * lag_days))"),
    ("any lag value is accepted", "if not isinstance(lag_days, int) or isinstance(lag_days, bool) or lag_days not in LAG_CHOICES:", "if False:"),
    ("a choice is confirmed whenever enough unseen days exist", 'out["confirmed"] = ch == CURRENT_METHOD or mine <= cur', 'out["confirmed"] = True'),
    ("'clearly better' ignores the margin", "mine <= CLEAR_MARGIN * cur", "mine <= cur"),
    ("the bias sign is flipped", '"bias": sum(signed) / n', '"bias": -sum(signed) / n'),
    ("the rmse is the mean miss", '"rmse": math.sqrt(sum(e * e for e in errs) / n)', '"rmse": sum(errs) / n'),
    ("the worst day is the best day", '"max_abs": max(errs)', '"max_abs": min(errs)'),
    ("curtailed days are kept", "usable = [d for d in days if not d.curtailed]", "usable = list(days)"),
    ("the cut-off day is unseen", 'd.date > holdout_after else "train"', 'd.date >= holdout_after else "train"'),
    ("the oldest pairs are used instead of the newest", "return out[-WINDOW_DAYS:]", "return out[:WINDOW_DAYS]"),
    ("the choice is made on the unseen days", 'key=lambda n: (seg["train"][n]["mae"], methods.index(n)))', 'key=lambda n: (seg["holdout"][n]["mae"], methods.index(n)))'),
    ("the lower clip is gone from ratio7", "return max(lo, min(RATIO_CLIP[1], a / f))", "return max(0.0, min(RATIO_CLIP[1], a / f))"),
    ("the upper clip is gone", "return max(lo, min(RATIO_CLIP[1], a / f))", "return max(lo, a / f)"),
    ("the ratio is a mean, not a median", "return statistics.median(_clipped(f, a, lo) for _d, f, a in pairs)", "return statistics.fmean(_clipped(f, a, lo) for _d, f, a in pairs)"),
    ("one usable pair is enough", "MIN_DAYS = 5 ", "MIN_DAYS = 1 "),
    ("the look-back is unlimited", "if lo <= d.date < ctx.target and d.actual is not None and f is not None", "if d.date < ctx.target and d.actual is not None and f is not None"),
    ("a method may use the target day or later days", "if lo <= d.date < ctx.target and d.actual is not None and f is not None", "if lo <= d.date and d.actual is not None and f is not None"),
    ("the shrink weights are swapped", "return None if a is None or b is None else w * a + (1.0 - w) * b", "return None if a is None or b is None else (1.0 - w) * a + w * b"),
    ("the split uses the wrong side of the cut", "bright = ctx.raw >= cut", "bright = ctx.raw < cut"),
    ("a day is scored when some method could not answer", "if any(p is None for p in preds.values()):", "if all(p is None for p in preds.values()):"),
    ("forecasts below 1 kWh make ratios", "f >= MIN_FORECAST_KWH:", "f >= 0.0:"),
    ("unseen days may be the training sample", 'sel = [r for r in rows if r["segment"] == segment]', "sel = list(rows)"),
    ("a duplicated date is accepted", "if d in seen:", "if False:"),
    ("an unsorted table is accepted", "if any(a.date >= b.date for a, b in zip(days, days[1:])):", "if False:"),
    ("the day limit is not enforced", "if len(rows) > MAX_DAYS:", "if False:"),
    ("the source limit is not enforced", "if len(sources) > MAX_SOURCES:", "if False:"),
    ("a boolean passes as a number", "if isinstance(x, bool) or not isinstance(x, (int, float))", "if not isinstance(x, (int, float))"),
    ("the choice ignores the minimum of training days", "if n_tr >= MIN_TRAIN_SCORED:", "if n_tr >= 0:"),
    ("a write-mode open is added", 'with open(args.json_out, "w", encoding="utf-8", newline="\\n") as h:', 'with open(args.json_out, "w", encoding="utf-8", newline="\\n") as h, open("x.txt", "w") as _g:'),
]


def battery(M, rec) -> None:
    sec_input_fast(M, rec)
    sec_methods_fast(M, rec)
    sec_leak_fast(M, rec)
    sec_choice_fast(M, rec)
    sec_curtailed_fast(M, rec)
    sec_hygiene_fast(M, rec)
    sec_lag_fast(M, rec)
    sec_verdict_fast(M, rec)
    sec_sync_fast(M, rec)


def refused(M, obj) -> bool:
    try:
        M.parse_days(obj)
        return False
    except ValueError:
        return True


def sec_input_fast(M, rec) -> None:
    good = {"date": "2026-11-12", "actual_kwh": 3.0, "forecasts": {"a": 5.0}}
    rec("[1] a boolean actual is refused", refused(M, {"schema": M.SCHEMA, "days": [dict(good, actual_kwh=True)]}))
    rec("[1] a duplicated date is refused", refused(M, {"schema": M.SCHEMA, "days": [good, dict(good)]}))
    rec("[1] a valid day parses", not refused(M, {"schema": M.SCHEMA, "days": [good]}))
    rec("[1] too many days are refused", refused(M, {"schema": M.SCHEMA, "days": [
        {"date": (date(2000, 1, 1) + timedelta(days=i)).isoformat(), "actual_kwh": 1.0, "forecasts": {}} for i in range(M.MAX_DAYS + 1)]}))
    rec("[1] too many sources are refused", refused(M, {"schema": M.SCHEMA, "days": [
        dict(good, forecasts={f"s{i}": 1.0 for i in range(M.MAX_SOURCES + 1)})]}))


def sec_methods_fast(M, rec) -> None:
    act7 = (8.0, 12.0, 6.0, 9.0, 16.0, 5.0, 7.0)
    base = [(i, 10.0, a) for i, a in zip(range(1, 8), act7)]
    c = ctx(M, 8, 20.0, base)
    rec("[2] ratio7 is the median (16, not the mean's 18) and recent_avg and shrunk50", close(M.m_ratio7(c), 16.0) and close(M.m_recent_avg(c), 9.0) and close(M.METHODS["shrunk50"](c), 12.5))
    rec("[2] shrunk75 weights ratio7", close(M.METHODS["shrunk75"](c), 14.25))
    rec("[2] the window is the newest 7 pairs", close(M.m_ratio7(ctx(M, 10, 20.0, [(2, 10.0, 90.0)] + [(i, 10.0, a) for i, a in zip(range(3, 10), act7)])), 16.0))
    rec("[2] four pairs: no prediction", M.m_ratio7(ctx(M, 8, 20.0, base[:4])) is None)
    rec("[2] five pairs: a prediction", M.m_ratio7(ctx(M, 8, 20.0, base[:5])) is not None)
    edge = [(i, 10.0, a) for i, a in zip(range(6, 11), act7)]
    rec("[2] pairs older than 14 days are not used", M.m_ratio7(ctx(M, 21, 20.0, edge)) is None and M.m_ratio7(ctx(M, 20, 20.0, edge)) is not None)
    rec("[2] a later day in the past list is never used", M.m_ratio7(ctx(M, 20, 20.0, edge[:4] + [(20, 10.0, 5.0), (25, 10.0, 5.0)])) is None)
    low = [(i, 37.5, 3.6) for i in range(1, 5)] + [(i, 10.0, 10.0) for i in range(5, 8)]
    c3 = ctx(M, 8, 30.0, low)
    rec("[2] the floor: 0.10, none and 0.25", close(M.m_ratio7(c3), 3.0) and close(M.m_ratio7_nofloor(c3), 2.88) and close(M.m_ratio7_floor25(c3), 7.5))
    rec("[2] the upper clip", close(M.m_ratio7(ctx(M, 8, 20.0, [(i, 10.0, 50.0) for i in range(1, 8)])), 60.0))
    f, rt = (4.0, 6.0, 8.0, 20.0, 22.0, 24.0, 26.0), (0.5, 0.5, 0.5, 1.0, 1.0, 1.0, 1.0)
    sp = [(i + 1, fi, fi * ri) for i, (fi, ri) in enumerate(zip(f, rt))]
    rec("[2] the split ratio", close(M.m_ratio_split(ctx(M, 8, 30.0, sp)), 30.0) and close(M.m_ratio_split(ctx(M, 8, 5.0, sp)), 2.5))
    f5, r5 = (10.0, 12.0, 14.0, 16.0, 18.0), (0.5, 0.5, 1.0, 1.0, 1.0)
    sp5 = [(i + 1, fi, fi * ri) for i, (fi, ri) in enumerate(zip(f5, r5))]
    rec("[2] the split falls back", close(M.m_ratio_split(ctx(M, 8, 6.0, sp5)), 6.0))
    tiny = [(-2, 0.99, 5.0), (-1, 0.5, 5.0)] + base[:4]
    rec("[2] a forecast below 1 kWh is not a pair", M.m_ratio7(ctx(M, 8, 20.0, tiny)) is None)


def sec_leak_fast(M, rec) -> None:
    base = world(M, 11, "skilled")
    p0 = preds_by_date(M.run_bakeoff(base, CUT))
    ok = True
    for t in (30, 45):
        tampered = []
        for d in base:
            i = (d.date - START).days
            tampered.append(M.Day(d.date, 12345.0, d.forecasts, d.curtailed) if i == t else
                            M.Day(d.date, 777.0, {k: 555.0 for k in d.forecasts}, d.curtailed) if i > t else d)
        p1 = preds_by_date(M.run_bakeoff(tampered, CUT))
        ok = ok and all(p0[k] == p1.get(k) for k in p0 if k <= day(t).isoformat())
    rec("[3] tampering with the target day and all later days changes no earlier or own prediction", ok)
    w = world(M, 12, "flip")
    e0 = M.run_bakeoff(w, CUT)["sources"]["src"]
    e1 = M.run_bakeoff([d if d.date <= CUT else M.Day(d.date, 4242.0, {k: 99.0 for k in d.forecasts}, False) for d in w], CUT)["sources"]["src"]
    rec("[3] tampering with every unseen day changes nothing chosen or scored before the cut-off",
        e0["segments"]["train"] == e1["segments"]["train"] and e0["chosen_on_training"] == e1["chosen_on_training"])
    rec("[3] the cut-off day is training", all(r["segment"] == ("holdout" if r["date"] > CUT.isoformat() else "train") for r in e0["rows"]))
    seen = {"bad": 0}

    def spy(c):
        if any(d.date >= c.target for d in c.past):
            seen["bad"] += 1
        return c.raw
    M.run_bakeoff(table(M, [(i, 5.0 + i % 3, {"src": 6.0}) for i in range(30)]), CUT, methods={"spy": spy})
    rec("[3] a spy never sees the target day or a later one", seen["bad"] == 0)


def sec_choice_fast(M, rec) -> None:
    e = M.run_bakeoff(world(M, 21, "flip"), CUT)["sources"]["src"]
    rec("[4] the choice is made before the cut-off, the unseen days only judge it", e["chosen_on_training"] != e["best_on_holdout_info_only"])
    tr = e["segments"]["train"]
    rec("[4] the chosen method has the lowest training miss", all(tr[e["chosen_on_training"]]["mae"] <= tr[n]["mae"] for n in M.METHODS))
    few = M.run_bakeoff(table(M, [(i, 5.0 + (i % 4), {"src": 7.0 + (i % 5)}) for i in range(12)]), CUT)["sources"]["src"]
    rec("[4] too few training days: nothing chosen", few["chosen_on_training"] is None)
    w5 = world(M, 1, "skilled")
    try:
        M.run_bakeoff([w5[1], w5[0]] + w5[2:], CUT)
        rec("[4] an unsorted table is refused", False)
    except ValueError:
        rec("[4] an unsorted table is refused", True)
    sk = M.run_bakeoff(world(M, 2, "skilled"), CUT)["sources"]["src"]
    rec("[6] a skilled source: the choice is a ratio method", sk["chosen_on_training"] not in ("raw", "recent_avg"))
    ns = M.run_bakeoff(world(M, 2, "noskill"), CUT)["sources"]["src"]
    rec("[6] a source with no skill: recent_avg wins the unseen days", ns["segments"]["holdout"]["recent_avg"]["mae"] < 0.5 * ns["segments"]["holdout"]["ratio7"]["mae"])
    rec("[4] the segments hold the right number of days", ns["segments"]["train"]["_days"] + ns["segments"]["holdout"]["_days"] == ns["scored_days"])


def sec_curtailed_fast(M, rec) -> None:
    rows = [(i, 8.0 + 3.0 * math.sin(i / 3.0), {"src": 10.0 + (i % 5)}) for i in range(50)]
    a = M.run_bakeoff(table(M, [r for r in rows if r[0] != 25]), CUT)
    b = M.run_bakeoff(table(M, [r for r in rows if r[0] != 25] + [(25, 0.2, {"src": 30.0}, True)]), CUT)
    rec("[5] a curtailed day is dropped completely", b["curtailed_dropped"] == 1 and rows_of(a) == rows_of(b))


def sec_hygiene_fast(M, rec) -> None:
    src = TOOL_PATH.read_text(encoding="utf-8") if M is REAL else getattr(M, "_source", SOURCE)
    tree = ast.parse(src)
    opens = [n for n in ast.walk(tree) if isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and n.func.id == "open"]
    writes = [n for n in opens if len(n.args) > 1 and isinstance(n.args[1], ast.Constant) and "w" in str(n.args[1].value)]
    rec("[8] exactly one write-mode open", len(writes) == 1)


def sec_lag_fast(M, rec) -> None:
    """[3b] the lag option: --lag-days 1 also hides the day before the target (a forecast made before that day is complete)."""
    gaps: dict[int, set] = {0: set(), 1: set()}
    reported = {}
    for lag in (0, 1):
        def gap_spy(c, lag=lag):
            if c.past:
                gaps[lag].add(min((c.target - d.date).days for d in c.past))
            return c.raw
        reported[lag] = M.run_bakeoff(table(M, [(i, 5.0 + i % 3, {"src": 6.0}) for i in range(40)]), CUT, methods={"spy": gap_spy}, lag_days=lag)["lag_days"]
    rec("[3b] lag 0: the newest day a method sees is the day before the target; lag 1: two days before; the report says which", gaps[0] == {1} and gaps[1] == {2} and reported == {0: 0, 1: 1}, str((gaps, reported)))
    base = world(M, 11, "skilled")
    t = 35
    tampered = [M.Day(d.date, 5000.0, {k: 3.0 for k in d.forecasts}, d.curtailed) if (d.date - START).days == t - 1 else d for d in base]
    k = day(t).isoformat()
    a1, b1 = preds_by_date(M.run_bakeoff(base, CUT, lag_days=1)), preds_by_date(M.run_bakeoff(tampered, CUT, lag_days=1))
    a0, b0 = preds_by_date(M.run_bakeoff(base, CUT, lag_days=0)), preds_by_date(M.run_bakeoff(tampered, CUT, lag_days=0))
    rec("[3b] lag 1: tampering with the day before the target changes none of its predictions", k in a1 and k in b1 and a1[k] == b1[k])
    rec("[3b] lag 0: the same tamper does change them (the lag setting is what hides the day)", k in a0 and k in b0 and a0[k] != b0[k])
    bad_ok = True
    for bad in (2, -1, True, 1.0, "1", None):
        try:
            M.run_bakeoff(base, CUT, lag_days=bad)
            bad_ok = False
        except ValueError:
            pass
    rec("[3b] a lag other than 0 or 1 (2, -1, True, 1.0, text, None) is refused", bad_ok)


def sec_verdict_fast(M, rec) -> None:
    """[4b] the figures and the verdict, on tables built for them. The methods are stubs, so every number is computed by hand."""
    def build(ho_f, ho_a, n_train=10):
        rows = [(i, 10.0 + (i % 3), {"src": 10.0 + (i % 3)}) for i in range(n_train)]            # training days: forecast equals measured
        rows += [(CUT_I + 1 + k, a, {"src": f}) for k, (f, a) in enumerate(zip(ho_f, ho_a))]
        return table(M, rows)

    # hand-computed figures: forecasts 10 12 8 14 6, measured 9 15 8 10 7 on the unseen days
    t = build([10.0, 12.0, 8.0, 14.0, 6.0], [9.0, 15.0, 8.0, 10.0, 7.0])
    e = M.run_bakeoff(t, CUT, methods={"ratio7": lambda c: c.raw, "under": lambda c: c.raw * 0.5})["sources"]["src"]
    h, tr = e["segments"]["holdout"], e["segments"]["train"]
    rec("[4b] the holdout figures of a method that predicts the forecast: n 5, mean miss 1.8, bias +0.2, rmse sqrt(5.4), worst 4",
        h["ratio7"]["n"] == 5 and close(h["ratio7"]["mae"], 1.8) and close(h["ratio7"]["bias"], 0.2) and close(h["ratio7"]["rmse"], math.sqrt(5.4))
        and close(h["ratio7"]["max_abs"], 4.0), str(h["ratio7"]))
    rec("[4b] the holdout figures of a method that predicts half the forecast: mean miss 4.8, bias -4.8 (too little), rmse sqrt(27.6), worst 9",
        close(h["under"]["mae"], 4.8) and close(h["under"]["bias"], -4.8) and close(h["under"]["rmse"], math.sqrt(27.6)) and close(h["under"]["max_abs"], 9.0),
        str(h["under"]))
    rec("[4b] the training figures: exact for ratio7 (all zero), mean miss and bias 5.45 for half the forecast",
        close(tr["ratio7"]["mae"], 0.0) and close(tr["ratio7"]["rmse"], 0.0) and close(tr["under"]["mae"], 5.45) and close(tr["under"]["bias"], -5.45)
        and tr["_days"] == 10 and h["_days"] == 5, str(tr))
    rec("[4b] the present method is chosen on training and the verdict says it was itself the best choice",
        e["chosen_on_training"] == "ratio7" and e["confirmed"] is True and e["clearly_better_than_current"] is False
        and "present method was itself the best choice" in e["verdict"], e["verdict"])

    # the choice loses on the unseen days: ratio7 stub is off by 1 kWh always; alt is off by 0.1 before the cut-off and by `ho_off` after it
    def pair(ho_off):
        f = [10.0, 11.0, 12.0, 10.0, 11.0, 12.0]
        return M.run_bakeoff(build(f, f), CUT, methods={"ratio7": lambda c: c.raw + 1.0,
                                                          "alt": lambda c, ho_off=ho_off: c.raw + (0.1 if c.target <= CUT else ho_off)})["sources"]["src"]
    worse = pair(3.0)
    rec("[4b] chosen on the earlier days (alt), then WORSE than the present method on 6 unseen days: not confirmed, verdict warns do not switch",
        worse["chosen_on_training"] == "alt" and worse["confirmed"] is False and worse["clearly_better_than_current"] is False
        and "WORSE" in worse["verdict"] and "do not switch" in worse["verdict"] and "clearly better" not in worse["verdict"], worse["verdict"])
    same = pair(0.95)
    rec("[4b] no worse but not clearly better (miss 0.95 against 1.0): confirmed, not 'clearly', verdict says so and does not say WORSE",
        same["confirmed"] is True and same["clearly_better_than_current"] is False and "no worse than the present method" in same["verdict"]
        and "WORSE" not in same["verdict"], same["verdict"])
    clear = pair(0.5)
    rec("[4b] clearly better (miss 0.5 against 1.0): confirmed and clearly better, verdict says so",
        clear["confirmed"] is True and clear["clearly_better_than_current"] is True and "clearly better than the present method" in clear["verdict"]
        and "WORSE" not in clear["verdict"], clear["verdict"])


def sec_sync_fast(M, rec) -> None:
    """[10a] the constants of the tool's ratio7 are those of the engine (intelligence/pv.py)."""
    from intelligence import pv as PV
    rec("[10] window, minimum pairs, clip, minimum forecast and look-back of ratio7 equal the engine's",
        M.WINDOW_DAYS == PV.RATIO_WINDOW_DAYS and M.MIN_DAYS == PV.RATIO_MIN_PAIRS and tuple(M.RATIO_CLIP) == tuple(PV.RATIO_CLIP)
        and M.MIN_FORECAST_KWH == PV.MIN_FORECAST_KWH and M.LOOKBACK_DAYS == PV.RATIO_WINDOW_DAYS + 7,
        str((M.WINDOW_DAYS, M.MIN_DAYS, M.RATIO_CLIP, M.MIN_FORECAST_KWH, M.LOOKBACK_DAYS)))


def sec_sync(M) -> None:
    """[10b] on a table built from a synthetic history, every ratio7 prediction equals raw x PvModel.ratio (clip and minimum-forecast days included)."""
    print("== [10] the tool's ratio7 is the engine's")
    from intelligence.config import SiteConfig
    from intelligence.pv import PvModel
    from intelligence.synthetic import make_history
    cfg = SiteConfig(tz="Europe/London", pv_array_kwp=6.0, battery_capacity_kwh=24.0, max_grid_charge_kw=5.0)
    n = 45
    hist = make_history(START, n, cfg, seed=5, level=0.5, clearness=1.0)

    def fc(i: int) -> float:
        if i % 9 == 4:
            return 0.5                    # below the 1 kWh minimum: not a pair
        if i % 11 == 6:
            return 1.0                    # the smallest forecast that counts: a big ratio, clipped at 3.0
        if i % 13 == 8:
            return 400.0                  # a huge forecast: a ratio below 0.10, clipped up
        return 6.0 + (i * 7) % 11
    fcs = {"src": {day(i): fc(i) for i in range(n)}}
    tab = M.table_from_history(hist, cfg, fcs, day(0), day(n - 1))
    days = M.parse_days(tab)
    rep = M.run_bakeoff(days, CUT, methods={"ratio7": M.METHODS["ratio7"]})
    rows = rows_of(rep)
    pm = PvModel(hist, cfg, fcs, skill_gate=False, recent_envelope=False)
    expected_days, mismatches = set(), []
    for d in days:
        r, _n = pm.ratio("src", d.date)
        f = d.forecasts["src"]
        if d.actual is not None and f is not None and r is not None:
            expected_days.add(d.date.isoformat())
    for row in rows:
        r, _n = pm.ratio("src", date.fromisoformat(row["date"]))
        if r is None or not close(row["pred"]["ratio7"], row["raw"] * r, 1e-9):
            mismatches.append((row["date"], row["pred"]["ratio7"], None if r is None else row["raw"] * r))
    check("the table has enough scored days to mean something (at least 20)", len(rows) >= 20, str(len(rows)))
    check("the tool scores exactly the days on which the engine has a ratio", {r["date"] for r in rows} == expected_days)
    check("every ratio7 prediction equals the raw forecast times PvModel.ratio, to 1e-9", not mismatches, str(mismatches[:3]))
    raw_ratios = [d.actual / d.forecasts["src"] for d in days if d.actual is not None and d.forecasts["src"] >= M.MIN_FORECAST_KWH]
    check("the table really has ratios beyond both clips (above 3.0 and below 0.10), so the clip is part of what is compared",
          any(r > M.RATIO_CLIP[1] for r in raw_ratios) and any(r < M.RATIO_CLIP[0] for r in raw_ratios), str((max(raw_ratios), min(raw_ratios))))


def run_mutants() -> None:
    print("== [9] mutation: the tool with one fault each, applied in memory; the checks must notice")
    killed = 0
    for i, (name, old, new) in enumerate(MUTANTS):
        if SOURCE.count(old) != 1:
            check(f"mutant '{name}' applies exactly once", False, f"{SOURCE.count(old)} occurrences")
            continue
        text = SOURCE.replace(old, new)
        mod = load_tool(text, f"pv_bakeoff_mutant_{i}")
        mod._source = text
        fails: list[str] = []
        try:
            battery(mod, Rec(fails))
        except Exception as exc:                      # noqa: BLE001 - a crash is also a detection
            fails.append(f"crash: {type(exc).__name__}")
        check(f"mutant '{name}' is caught ({len(fails)} check(s) noticed)", bool(fails), "SURVIVED")
        killed += 1 if fails else 0
        sys.modules.pop(f"pv_bakeoff_mutant_{i}", None)
    check(f"{killed} of {len(MUTANTS)} mutants killed", killed == len(MUTANTS), str(killed))


def run_all() -> None:
    sec_input(REAL)
    sec_methods(REAL)
    sec_leak(REAL)
    sec_choice(REAL)
    sec_curtailed(REAL)
    sec_worlds(REAL)
    sec_cli(REAL)
    sec_hygiene(REAL)
    print("== [3b] the lag option, [4b] the figures and the verdict on hand-computed tables, [10] the tool's ratio7 is the engine's")
    real = Rec(None)
    sec_lag_fast(REAL, real)
    sec_verdict_fast(REAL, real)
    sec_sync_fast(REAL, real)
    sec_sync(REAL)
    if FAILURES:
        print("\nmutation checks skipped: the real tool fails the checks above")
    else:
        run_mutants()


run_all()
print("")
if FAILURES:
    print(f"{len(FAILURES)} check(s) FAILED:")
    for f in FAILURES:
        print("  -", f)
    sys.exit(1)
print("all PV bake-off checks passed")
