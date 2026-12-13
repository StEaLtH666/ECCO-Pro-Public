#!/usr/bin/env python3
"""Advice versus what ran (intelligence/advice_vs_ran.py): the SHADOW comparison of the logged charge-target advice with the target
that ran and the level the night ended at.

  [1] match_advice: the latest OK advice issued at or before the window opened; hindsight, other kinds, BLOCKED, no target and
      non-overlapping windows never match; ties
  [2] compare_night: every target verdict (followed, above, below, skipped, held, overridden, fallback, unknown, no advice) and every
      reach verdict, the tolerance edges
  [3] summarise and build_block: counts, follow rate, mean differences, ordering, the newest nights, the size bound, failures
  [4] ran_records_from_history: start and end SOC from the hourly history, never a guess
  [5] nothing leaks and nothing is applied: constant words only, JSON-safe, deterministic, inputs unchanged, static checks
"""

from __future__ import annotations

import ast
import copy
import json
import sys
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from intelligence import advice_vs_ran as av  # noqa: E402
from intelligence.history import History, HourRecord  # noqa: E402
from intelligence.timeutil import ts  # noqa: E402

FAILURES: list[str] = []


def check(name: str, condition: bool, detail: str = "") -> None:
    if condition:
        print(f"  PASS  {name}")
    else:
        FAILURES.append(name)
        print(f"  FAIL  {name}" + (f" - {detail}" if detail else ""))


UTC = timezone.utc
WS = datetime(2030, 2, 1, 0, 30, tzinfo=UTC)
WE = datetime(2030, 2, 1, 5, 30, tzinfo=UTC)


def iso(d: datetime) -> str:
    return d.isoformat()


def adv(target=80.0, issued=None, ws=WS, we=WE, **kw) -> dict:
    r = {"advice_id": 1, "kind": "charge_target", "status": "OK", "issued_utc": iso(issued or (WS - timedelta(hours=3))),
         "window_start_utc": iso(ws), "window_end_utc": iso(we), "target_soc_pct": target, "effective_reserve_pct": 40.0,
         "conservative_fallback": 0}
    r.update(kw)
    return r


def ran(target=80.0, end=80.0, **kw) -> dict:
    r = {"night": "2030-02-01", "window_start_utc": iso(WS), "window_end_utc": iso(WE), "ran_target_pct": target,
         "target_basis": "INTENT", "start_soc_pct": 30.0, "end_soc_pct": end}
    r.update(kw)
    return r


# ---------------------------------------------------------------- [1] match_advice
print("[1] match_advice")
a_old = adv(70.0, issued=WS - timedelta(hours=9), advice_id=1)
a_new = adv(75.0, issued=WS - timedelta(hours=2), advice_id=2)
a_late = adv(90.0, issued=WS + timedelta(minutes=1), advice_id=3)
m, n = av.match_advice([a_old, a_new, a_late], WS, WE)
check("the latest advice issued before the window opened is matched (hindsight is not)", m is a_new and n == 2)
m2, _ = av.match_advice([adv(60.0, issued=WS, advice_id=4)], WS, WE)
check("advice issued exactly at the window start counts", m2 is not None and m2["target_soc_pct"] == 60.0)
check("another kind is never matched", av.match_advice([adv(kind="dump_to_grid")], WS, WE)[0] is None)
check("BLOCKED and INSUFFICIENT_DATA advice is never matched", av.match_advice([adv(status="BLOCKED"), adv(status="INSUFFICIENT_DATA")], WS, WE)[0] is None)
check("no target, a target above 100 or a NaN target never matches", av.match_advice([adv(None), adv(120.0), adv(float("nan")), adv(True)], WS, WE)[0] is None)
check("a window that does not overlap the night's never matches",
      av.match_advice([adv(ws=WE + timedelta(hours=1), we=WE + timedelta(hours=6))], WS, WE)[0] is None
      and av.match_advice([adv(ws=WS - timedelta(hours=10), we=WS)], WS, WE)[0] is None)
check("a partly overlapping window matches", av.match_advice([adv(ws=WS + timedelta(hours=2), we=WE + timedelta(hours=4))], WS, WE)[0] is not None)
check("a naive or unreadable time never matches", av.match_advice([adv(issued=datetime(2030, 2, 1, 0, 0)), adv(window_start_utc="x")], WS, WE)[0] is None)
check("the same issue time keeps the higher advice id", av.match_advice([adv(50.0, advice_id=7), adv(55.0, advice_id=9), adv(52.0, advice_id=8)], WS, WE)[0]["advice_id"] == 9)
check("rows that are not mappings are skipped", av.match_advice([None, 5, "x", a_new], WS, WE)[0] is a_new)
check("an empty or missing list matches nothing", av.match_advice([], WS, WE) == (None, 0) and av.match_advice(None, WS, WE) == (None, 0))

# ---------------------------------------------------------------- [2] compare_night
print("[2] compare_night")
A = [adv(80.0)]
cn = av.compare_night(A, ran(80.0, 80.0))
check("same target and the end level reached: FOLLOWED and ADVICE_REACHED", cn["target_verdict"] == av.V_FOLLOWED and cn["reach_verdict"] == av.R_REACHED
      and cn["delta_target_pct"] == 0.0 and cn["delta_end_pct"] == 0.0 and cn["advice_target_pct"] == 80.0)
check("the tolerance edge is inclusive for the target (2 points) and not beyond",
      av.compare_night(A, ran(82.0))["target_verdict"] == av.V_FOLLOWED and av.compare_night(A, ran(78.0))["target_verdict"] == av.V_FOLLOWED
      and av.compare_night(A, ran(82.1))["target_verdict"] == av.V_ABOVE and av.compare_night(A, ran(77.9))["target_verdict"] == av.V_BELOW)
check("RAN_ABOVE carries the signed difference", av.compare_night(A, ran(95.0))["delta_target_pct"] == 15.0)
check("RAN_BELOW carries the signed difference", av.compare_night(A, ran(60.0))["delta_target_pct"] == -20.0)
check("the reach edge is inclusive (3 points) and not beyond",
      av.compare_night(A, ran(80.0, 83.0))["reach_verdict"] == av.R_REACHED and av.compare_night(A, ran(80.0, 77.0))["reach_verdict"] == av.R_REACHED
      and av.compare_night(A, ran(80.0, 83.1))["reach_verdict"] == av.R_ENDED_ABOVE and av.compare_night(A, ran(80.0, 76.9))["reach_verdict"] == av.R_ENDED_BELOW)
check("an unrecorded end level is END_UNKNOWN, not a miss", av.compare_night(A, ran(80.0, None))["reach_verdict"] == av.R_END_UNKNOWN)
check("an unknown target is TARGET_UNKNOWN and the end level is still compared",
      (lambda r: r["target_verdict"] == av.V_TARGET_UNKNOWN and r["reach_verdict"] == av.R_REACHED and r["delta_target_pct"] is None)(av.compare_night(A, ran(None, 79.0))))
check("Skip tonight is SKIPPED and nothing else is compared", (lambda r: r["target_verdict"] == av.V_SKIPPED and r["reach_verdict"] == av.R_NOT_ASSESSED)(
    av.compare_night(A, ran(None, 30.0, skipped=True))))
check("Hold battery is HELD and not compared", (lambda r: r["target_verdict"] == av.V_HELD and r["reach_verdict"] == av.R_NOT_ASSESSED)(
    av.compare_night(A, ran(None, 30.0, hold=True))))
check("Prepare for power cut is OVERRIDDEN (also when only its basis and 100 percent are given)",
      av.compare_night(A, ran(100.0, 100.0, power_cut_prepare=True))["target_verdict"] == av.V_OVERRIDDEN
      and av.compare_night(A, ran(100.0, 100.0, target_basis="POWER_CUT_PREPARE"))["target_verdict"] == av.V_OVERRIDDEN)
check("100 percent from another basis is a real target, not an override", av.compare_night(A, ran(100.0, 100.0))["target_verdict"] == av.V_ABOVE)
check("a conservative-fallback advice is told apart", av.compare_night([adv(80.0, conservative_fallback=1)], ran(80.0))["target_verdict"] == av.V_FALLBACK)
check("no advice is NO_ADVICE_LOGGED and the end level is not judged", (lambda r: r["target_verdict"] == av.V_NO_ADVICE and r["reach_verdict"] == av.R_NOT_ASSESSED
                                                                       and r["advice_target_pct"] is None)(av.compare_night([], ran())))
check("a record without a usable window has no advice", av.compare_night(A, {"night": "2030-02-01", "ran_target_pct": 80.0})["target_verdict"] == av.V_NO_ADVICE)
check("an unknown basis word is shown as UNKNOWN", av.compare_night(A, ran(80.0, target_basis="whatever the site calls it"))["target_basis"] == "UNKNOWN")
check("a hostile target or SOC is None, never a number", (lambda r: r["ran_target_pct"] is None and r["end_soc_pct"] is None and r["start_soc_pct"] is None)(
    av.compare_night(A, ran(float("nan"), "80", start_soc_pct=-5.0))))
check("a malformed night label is None", av.compare_night(A, ran(night=5))["night"] is None and av.compare_night(A, ran(night="x" * 50))["night"] is None)
check("the advice's own fields are echoed in UTC with the row count", cn["advice_issued_utc"].endswith("+00:00") and cn["advice_rows"] == 1)
check("every verdict the code can give is in the published vocabulary",
      all(av.compare_night(A, r)["target_verdict"] in av.TARGET_VERDICTS and av.compare_night(A, r)["reach_verdict"] in av.REACH_VERDICTS
          for r in (ran(80.0), ran(95.0), ran(None), ran(None, skipped=True), ran(None, hold=True), ran(100.0, power_cut_prepare=True))))

# ---------------------------------------------------------------- [3] summarise / build_block
print("[3] summarise and build_block")
nights = []
for i in range(16):
    s = WS + timedelta(days=i)
    e = WE + timedelta(days=i)
    a = adv(70.0 + i, issued=s - timedelta(hours=3), ws=s, we=e, advice_id=100 + i)
    nights.append((a, ran(70.0 + i + (0 if i % 3 else 10), 70.0 + i, night=(date(2030, 2, 1) + timedelta(days=i)).isoformat(),
                          window_start_utc=iso(s), window_end_utc=iso(e))))
adv_rows = [a for a, _r in nights]
ran_recs = [r for _a, r in nights]
blk = av.build_block(adv_rows, ran_recs[::-1])        # given newest first: the block orders them
check("at most MAX_NIGHTS nights, the newest, oldest first",
      len(blk["nights"]) == av.MAX_NIGHTS and blk["nights"][0]["night"] == "2030-02-03" and blk["nights"][-1]["night"] == "2030-02-16")
sm = blk["summary"]
check("the summary counts the nights it shows", sm["nights"] == 14 and sum(sm["target_verdicts"].values()) == 14 and sum(sm["reach_verdicts"].values()) == 14)
exp_above = sum(1 for r in blk["nights"] if r["target_verdict"] == av.V_ABOVE)
check("the follow rate is followed over compared", sm["target_compared"] == 14 and sm["follow_rate"] == round((14 - exp_above) / 14, 3), str(sm))
check("the mean target difference is the mean of the absolute deltas", sm["mean_abs_target_delta_pct"] == round(sum(abs(r["delta_target_pct"]) for r in blk["nights"]) / 14, 1))
check("status OK, shadow, nothing controlled", blk["status"] == "OK" and blk["read_only"] and blk["intelligence_controlled_nothing"] and blk["kinds"] == ["charge_target"])
check("the block is bounded and JSON-safe", len(json.dumps(blk, separators=(",", ":"), sort_keys=True).encode()) <= av.MAX_BYTES and json.dumps(blk, allow_nan=False) != "")
empty = av.summarise([])
check("an empty summary has no figure (never 0)", empty["follow_rate"] is None and empty["mean_abs_target_delta_pct"] is None and empty["nights"] == 0)
check("no ran records is NO_DATA with a constant reason", av.build_block(adv_rows, [])["status"] == "NO_DATA" and av.build_block(adv_rows, [])["reason"] == av.RS_NO_RECORDS)
check("non-list inputs are a BAD_INPUT block", av.build_block("x", [])["reason"] == av.RS_BAD_INPUT and av.build_block([], 5)["reason"] == av.RS_BAD_INPUT)
check("a ran record that is not a mapping is skipped", av.build_block(adv_rows, [None, 5, ran_recs[0]])["summary"]["nights"] == 1)
check("a window-less ran record is still a row (NO_ADVICE_LOGGED), the block does not fail", av.build_block(adv_rows, [{"night": "2030-03-01"}])["nights"][0]["target_verdict"] == av.V_NO_ADVICE)
txt = av.render_text(blk)
check("the text report names the shadow rule and the follow rate", "SHADOW" in txt and "follow rate" in txt, txt[:160])
check("the text report of something else is refused", av.render_text({}) == "not an advice-versus-ran block" and av.render_text(None) == "not an advice-versus-ran block")
check("the report of a small block names the reason", "NO_RAN_RECORDS" in av.render_text(av.build_block([], [])))

# ---------------------------------------------------------------- [3b] the Scorecard spelling of a row (what the store returns)
print("[3b] the Scorecard spelling of an advice row and nights_from_advice")


def sc_row(target=80.0, issued=None, ws=WS, we=WE, aid="advice_log:7", **kw) -> dict:
    """An advice row as RuntimeStateStore.advice_rows / Scorecard.advice_records return it (NOT the table's column names)."""
    r = {"kind": "charge_target", "status": "OK", "issued_at": iso(issued or (WS - timedelta(hours=3))), "window_start": iso(ws),
         "window_end": iso(we), "target_soc_pct": target, "export_kwh": None, "export_kw": None, "effective_reserve_pct": 40.0,
         "conservative_fallback": False, "dump_advisable": True, "advice_id": aid}
    r.update(kw)
    return r


m1, n1 = av.match_advice([sc_row(70.0)], WS, WE)
check("a row in the Scorecard spelling matches (issued_at, window_start, window_end)", m1 is not None and n1 == 1 and m1["target_soc_pct"] == 70.0)
check("the night's row reports its issue time from the Scorecard spelling",
      av.compare_night([sc_row(70.0)], ran(70.0, 70.0))["advice_issued_utc"] == iso(WS - timedelta(hours=3)))
check("a Scorecard row issued after the window opened is hindsight and never matches",
      av.match_advice([sc_row(70.0, issued=WS + timedelta(minutes=1))], WS, WE)[0] is None)
tie_a = sc_row(60.0, issued=WS - timedelta(hours=2), aid="advice_log:9")
tie_b = sc_row(65.0, issued=WS - timedelta(hours=2), aid="advice_log:10")
check("ties on the issue time keep the higher advice id, read from the text advice_log:N (10 beats 9, not the text order)",
      av.match_advice([tie_b, tie_a], WS, WE)[0]["target_soc_pct"] == 65.0)
check("an unreadable advice id counts as -1 and the later list position then decides",
      av.match_advice([sc_row(61.0, issued=WS - timedelta(hours=2), aid="junk"), sc_row(62.0, issued=WS - timedelta(hours=2), aid=None)], WS, WE)[0]["target_soc_pct"] == 62.0
      and av._seq("advice_log:12") == 12 and av._seq(5) == 5 and av._seq(True) == -1 and av._seq("x:" + "9" * 40) == -1
      and av._seq(float("nan")) == -1)
both = sc_row(55.0, issued_utc=iso(WS - timedelta(hours=8)), window_start_utc=iso(WS + timedelta(days=3)),
              window_end_utc=iso(WE + timedelta(days=3)))
check("when a row carries both spellings the Scorecard one wins", av.match_advice([both], WS, WE)[0] is not None)
check("the table's own column spelling still matches", av.match_advice([adv(66.0)], WS, WE)[0]["target_soc_pct"] == 66.0)

TZ = timezone(timedelta(hours=-5))                          # a fixed offset standing for the site zone (the link passes the real zone)
n_ws, n_we = datetime(2030, 2, 1, 23, 30, tzinfo=TZ), datetime(2030, 2, 2, 5, 30, tzinfo=TZ)        # opens on 1 Feb local, 04:30 UTC to 10:30 UTC on 2 Feb
d1 = [sc_row(70.0, issued=n_ws - timedelta(hours=5), ws=n_ws, we=n_we, aid="advice_log:1"),
      sc_row(75.0, issued=n_ws - timedelta(hours=1), ws=n_ws, we=n_we, aid="advice_log:2"),
      sc_row(99.0, issued=n_ws + timedelta(hours=1), ws=n_ws, we=n_we, aid="advice_log:3")]            # issued after the window opened
now_after = n_we + timedelta(hours=1)
nf = av.nights_from_advice(d1, now_after, TZ)
check("one finished night, dated by the local date its window opened on, with the window the owner last saw",
      nf == [(date(2030, 2, 1), n_ws, n_we)], str(nf))
check("an open window (not ended at now) is not listed", av.nights_from_advice(d1, n_we - timedelta(minutes=1), TZ) == [])
check("a window that ends exactly now is finished", len(av.nights_from_advice(d1, n_we, TZ)) == 1)
many = [sc_row(80.0, issued=n_ws + timedelta(days=k) - timedelta(hours=2), ws=n_ws + timedelta(days=k), we=n_we + timedelta(days=k), aid=f"advice_log:{k}")
        for k in range(20)]
nf2 = av.nights_from_advice(many, n_we + timedelta(days=40), TZ)
check("only the newest MAX_NIGHTS nights are listed, oldest first",
      len(nf2) == av.MAX_NIGHTS and nf2 == sorted(nf2) and nf2[-1][0] == date(2030, 2, 20) and nf2[0][0] == date(2030, 2, 7), str([x[0] for x in nf2][:3]))
check("max_nights 0 or negative lists nothing", av.nights_from_advice(many, n_we + timedelta(days=40), TZ, 0) == [])
late_only = [sc_row(99.0, issued=n_ws + timedelta(hours=1), ws=n_ws, we=n_we, aid="advice_log:3")]
check("a night whose only advice was issued after its window opened (but before it ended) is not listed: that advice is hindsight",
      av.nights_from_advice(late_only, now_after, TZ) == [])
at_open = [sc_row(80.0, issued=n_ws, ws=n_ws, we=n_we, aid="advice_log:4")]
check("advice issued at the very second the window opened still counts (the same edge as match_advice)",
      av.nights_from_advice(at_open, now_after, TZ) == [(date(2030, 2, 1), n_ws, n_we)]
      and av.match_advice(at_open, n_ws, n_we)[0] is not None)
bad_rows = [None, 5, "x", {}, sc_row(80.0, status="BLOCKED"), sc_row(80.0, kind="dump_to_grid"), sc_row(None), sc_row(101.0), sc_row(float("nan")),
            sc_row(80.0, window_end=iso(n_ws), window_start=iso(n_ws)), sc_row(80.0, issued_at="not a time"), sc_row(80.0, issued_at="2030-02-01T10:00:00"),
            sc_row(80.0, window_start=None, window_end=None)]
check("unusable rows are skipped and nothing raises", av.nights_from_advice(bad_rows, now_after, TZ) == [])
check("a naive now, a missing zone or junk input lists nothing and never raises",
      av.nights_from_advice(d1, datetime(2030, 2, 3), TZ) == [] and av.nights_from_advice(d1, now_after, None) == []
      and av.nights_from_advice(None, now_after, TZ) == [] and av.nights_from_advice("junk", now_after, TZ) == [])
two_win = [sc_row(70.0, issued=n_ws - timedelta(hours=6), ws=n_ws, we=n_we, aid="advice_log:1"),
           sc_row(72.0, issued=n_ws - timedelta(hours=2), ws=n_ws - timedelta(minutes=30), we=n_we, aid="advice_log:2")]
nf3 = av.nights_from_advice(two_win, now_after, TZ)
check("two windows that open on one local date: the one issued last is kept (one night, not two)",
      len(nf3) == 1 and nf3[0][1] == n_ws - timedelta(minutes=30), str(nf3))
chain = av.build_block(d1, [{"night": "2030-02-01", "window_start_utc": iso(n_ws), "window_end_utc": iso(n_we), "ran_target_pct": None,
                             "target_basis": "UNKNOWN", "start_soc_pct": 30.0, "end_soc_pct": 76.0}])
check("the pipeline from Scorecard rows to a block: the 75 percent advice is found and the level 76 reached",
      chain["status"] == "OK" and chain["nights"][0]["advice_target_pct"] == 75.0 and chain["nights"][0]["reach_verdict"] == av.R_REACHED
      and chain["nights"][0]["target_verdict"] == av.V_TARGET_UNKNOWN, str(chain["nights"]))

# ---------------------------------------------------------------- [4] ran_records_from_history
print("[4] ran_records_from_history")
H = History([HourRecord(start=ts(datetime(2030, 2, 1, h, tzinfo=UTC)), soc_mean=30.0 + 10.0 * h, soc_min=30.0 + 10.0 * h, soc_max=30.0 + 10.0 * h)
             for h in range(0, 7)])
rr = av.ran_records_from_history(H, [(date(2030, 2, 1), WS, WE), (date(2030, 2, 9), WS + timedelta(days=8), WE + timedelta(days=8))])
check("two windows give two records, the target left unknown", len(rr) == 2 and rr[0]["ran_target_pct"] is None and rr[0]["target_basis"] == "UNKNOWN")
check("the SOC at the start and at the end come from the history", rr[0]["start_soc_pct"] is not None and rr[0]["end_soc_pct"] is not None and rr[0]["end_soc_pct"] > rr[0]["start_soc_pct"], str(rr[0]))
check("a window the history does not cover has no SOC (never a guess)", rr[1]["start_soc_pct"] is None and rr[1]["end_soc_pct"] is None)
check("a bad window is dropped", av.ran_records_from_history(H, [(date(2030, 2, 1), WE, WS), ("n", datetime(2030, 1, 1), WE)]) == [])
def hrs(spec: dict) -> History:
    return History([HourRecord(start=ts(datetime(2030, 2, 1, hh, tzinfo=UTC)), soc_mean=m, soc_min=lo, soc_max=hi) for hh, (m, lo, hi) in spec.items()])


H2 = hrs({3: (62.0, 55.0, 69.0), 4: (74.5, 69.0, 80.0), 5: (77.0, 74.0, 80.0), 6: (70.0, 66.0, 74.0)})
d_on_hour, d_half = datetime(2030, 2, 1, 5, 0, tzinfo=UTC), datetime(2030, 2, 1, 5, 30, tzinfo=UTC)
check("end_level: a window ending on the hour reads the LAST hour inside it (the hour that contains the second before), at its maximum, not the "
      "mean of the hour after the window", av.end_level(H2, d_on_hour) == 80.0 and av.end_level(H2, d_on_hour) != H2.soc_at(d_on_hour))
check("end_level: a window ending half past reads the hour it ends in", av.end_level(H2, d_half) == 80.0)
check("end_level: the hour's mean when the maximum was not recorded", av.end_level(History([HourRecord(start=ts(datetime(2030, 2, 1, 4, tzinfo=UTC)),
      soc_mean=71.0, soc_max=None)]), d_on_hour) == 71.0)
check("end_level: a missing last hour takes the nearest recorded hour, an earlier one before a later one",
      av.end_level(hrs({3: (62.0, 55.0, 69.0), 5: (77.0, 74.0, 80.0)}), d_on_hour) == 69.0)
check("end_level: nothing within the tolerance is None, never a guess", av.end_level(hrs({0: (30.0, 30.0, 30.0)}), d_on_hour) is None
      and av.end_level(History(), d_on_hour) is None)
check("end_level: a non-finite or non-numeric maximum falls back to the mean, then to None",
      av.end_level(hrs({4: (66.0, 60.0, float("nan"))}), d_on_hour) == 66.0 and av.end_level(hrs({4: (float("nan"), 60.0, float("nan"))}), d_on_hour) is None)
rr2 = av.ran_records_from_history(H2, [(date(2030, 2, 1), datetime(2030, 2, 1, 1, tzinfo=UTC), d_on_hour)], tol_hours=0)
check("ran_records_from_history uses end_level for the end (80 from the last window hour's maximum) and the hour mean of the opening hour "
      "for the start (not recorded at tolerance 0: None)",
      len(rr2) == 1 and rr2[0]["end_soc_pct"] == 80.0 and rr2[0]["start_soc_pct"] is None, str(rr2))
rr3 = av.ran_records_from_history(H2, [(date(2030, 2, 1), datetime(2030, 2, 1, 3, tzinfo=UTC), d_on_hour)], tol_hours=0)
check("... and with the opening hour recorded the start is its MEAN (62), the end its maximum's hour (80)",
      rr3[0]["start_soc_pct"] == 62.0 and rr3[0]["end_soc_pct"] == 80.0, str(rr3))
combined = av.build_block([adv(50.0)], rr[:1])
check("history-only records still compare the level the night ended at", combined["nights"][0]["target_verdict"] == av.V_TARGET_UNKNOWN
      and combined["nights"][0]["reach_verdict"] in (av.R_REACHED, av.R_ENDED_ABOVE, av.R_ENDED_BELOW))

# ---------------------------------------------------------------- [5] nothing leaks, nothing is applied
print("[5] nothing leaks and nothing is applied")
hostile = ran(80.0, 80.0, night="2030-02-01", target_basis="sensor.some_entity_id 192.168.1.5", extra_field="token abc")
out = av.compare_night(adv_rows[:1], hostile)
check("a hostile basis text and extra fields never reach the output", "sensor" not in json.dumps(out) and "192" not in json.dumps(out) and "token" not in json.dumps(out))
before = (copy.deepcopy(adv_rows), copy.deepcopy(ran_recs))
b1, b2 = av.build_block(adv_rows, ran_recs), av.build_block(adv_rows, ran_recs)
check("deterministic and the inputs are unchanged", b1 == b2 and (adv_rows, ran_recs) == before)
src_path = ROOT / "intelligence" / "advice_vs_ran.py"
text = src_path.read_text(encoding="utf-8")
tree = ast.parse(text)
mods = [(n.names[0].name if isinstance(n, ast.Import) else (n.module or "")).split(".")[0] for n in ast.walk(tree) if isinstance(n, (ast.Import, ast.ImportFrom))]
check("it imports no os, network, process, database, path or Home Assistant module",
      not set(mods) & {"os", "sys", "socket", "http", "urllib", "subprocess", "sqlite3", "pathlib", "requests", "homeassistant", "shutil"}, str(mods))
low = text.lower()
check("it carries no control vocabulary", not any(w in low for w in ("write_register", "modbus", "call_service", "mqtt", "api/services", "esphome.", "set_value")))
check("it reads no clock", "datetime.now" not in low and ".today(" not in low and "time.time" not in low and "utcnow" not in low)
check("the module is plain ASCII", all(ord(c) < 128 for c in text))

print("")
if FAILURES:
    print(f"{len(FAILURES)} check(s) FAILED in the advice-versus-ran suite:")
    for f_ in FAILURES:
        print("  -", f_)
    sys.exit(1)
print("all advice-versus-ran checks passed")
