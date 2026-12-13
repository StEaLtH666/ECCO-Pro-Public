"""Re-grade of an Intelligence acceptance grade with the owner's rulings (WP6, architecture 7.3; master record 1.16.0 lines 264 and 332).

The seven-day acceptance of 9-19 Nov 2026 ended "NOT ACCEPTED" under a grader whose rows rest on twelve provisional assumptions
(A1..A12). The owner ruled on the batch on 20 Nov 2026 (with qualifications that must appear wherever a row is reported) and left
other questions open. This module is the pure, read-only re-grade TOOL: it takes the rows of a grade as the grader published them
(a list of {id, result, summary, evidence}) and lays the owner's rulings over them, row by row, without ever changing the row as
graded. It does not copy the grader; it reads the grader's published row shape.

  RULINGS                 the rulings as DATA, each with its status (RULED, OPEN), its date, its reference and its qualification
  regrade(rows, ...)      the re-graded table: every row keeps `as_graded`; `regraded` says what the ruling makes of it
  grade_t11(cycles, ...)  T11 (the import table accepted and fresh after each next-day publication), gradable once PR-7 is live

PRINCIPLES (the owner's, 19-20 Nov): no threshold is changed and no PASS is manufactured retrospectively. A ruling that exists is
applied and named; a question that is OPEN is never answered here: both readings are shown and the row is OWNER_DECISION_REQUIRED.
The overall line never says ACCEPTED: acceptance is the owner's call (`acceptance_claimed` is always False).

THE RULINGS (data, below). RULED: Q8 is judged on the three formal checkpoints (A11, 20 Nov), every intermediate out-of-band read
stays listed and under investigation; Q2 and Q3 stay NOT_PROVEN under the seven-complete-day requirement (A1; the six-day Q3 failure is
preserved as supporting analysis, coverage never decides because wide bands flatter it, A3); Q4 stays NOT_PROVEN until the helper
evidence exists (A6; the library has no switch for "accept helper missing"); Q7 is never better than UNCERTAIN (A9); Q9 is reported as
provisional against an assumed band, with no real-world efficiency claim (A10); overlay entities with no history are "assumed off",
never "verified off" (A8). OPEN: whether the 72 clock-boundary rows of T3 are graded by hand for the whole window (A80 and A84 ruled the
four classes "by design" on 10 and 11 Nov), and which record stands for T2, T4 and T7 (default window end, or the labelled variant that
ends at the last history point).

Pure: no clock, file, network or write. Every tolerance below is a PROPOSED engineering value (not an owner value) and named.
"""

from __future__ import annotations

import math
from datetime import datetime, timedelta, timezone
from types import MappingProxyType
from typing import Any, Mapping, Sequence

REGRADE_VERSION = "ecco-regrade/1"
SCHEMA = "ecco-intel-regrade/1"

# statuses of a regraded row
AS_GRADED, RULED, OWNER_DECISION, NOT_ASSESSED = "AS_GRADED", "RULED", "OWNER_DECISION_REQUIRED", "NOT_ASSESSED"

# PROPOSED engineering constants (not owner values)
Q8_CHECKPOINT_TOL_S = 12 * 3600       # a formal checkpoint is judged on the daily read nearest to it, within this
T3_BOUNDARY_LEAD_S = 900              # a row is "just before" a boundary when the boundary follows it within this (the 900 s validity)
T11_PUBLICATION_LOCAL = (16, 0)       # the tariff integration's next-day publication, local wall clock (the planning documents' time)
T11_WINDOWS_REQUIRED = 3              # "three whole publication windows"

# the T3 classes the owner ruled "by design" (A80, A84): item -> the boundary it runs up to
T3_CLASSES = MappingProxyType({"predicted_day_load": "local_midnight", "pv_tomorrow": "local_midnight",
                               "dump_to_grid": "window_start", "charge_target": "window_end"})

RULINGS: Mapping[str, Mapping[str, Any]] = MappingProxyType({
    "A1": MappingProxyType({"status": RULED, "date": "2026-11-19", "rows": ("Q2", "Q3"), "rule": "SEVEN_COMPLETE_DAYS",
                            "text": "Q2 and Q3 need seven complete graded days; with fewer they stay NOT_PROVEN and the figures on the days "
                                    "present are a labelled supporting analysis only"}),
    "A3": MappingProxyType({"status": RULED, "date": "2026-11-20", "rows": ("Q2", "Q3"), "rule": "COVERAGE_NEVER_DECIDES",
                            "text": "wide prediction intervals are not evidence of accurate calibration: coverage never decides Q2 or Q3"}),
    "A6": MappingProxyType({"status": RULED, "date": "2026-11-20", "rows": ("Q4",), "rule": "NOT_PROVEN_UNTIL_HELPER_EVIDENCE",
                            "accept_helper_missing": False,
                            "text": "Q4 stays NOT_PROVEN until the missing helper evidence is resolved; helper values are not inferred from "
                                    "absent reason codes"}),
    "A8": MappingProxyType({"status": RULED, "date": "2026-11-20", "rows": ("Q4", "Q7"), "rule": "ASSUMED_OFF_NOT_VERIFIED",
                            "text": "overlay entities with no recorded history are 'assumed off (no recorded history)', never 'verified off'"}),
    "A9": MappingProxyType({"status": RULED, "date": "2026-11-20", "rows": ("Q7",), "rule": "NEVER_BETTER_THAN_UNCERTAIN",
                            "text": "Q7 is never better than UNCERTAIN while the TOU register's upper bits are undecoded"}),
    "A10": MappingProxyType({"status": RULED, "date": "2026-11-20", "rows": ("Q9",), "rule": "PROVISIONAL_ASSUMED_BAND",
                             "text": "Q9 is PASS (provisional, assumed band) at most: the measurement boundary and the tolerance are not "
                                     "independently established; no claim of real-world efficiency validation"}),
    "A11": MappingProxyType({"status": RULED, "date": "2026-11-20", "rows": ("Q8",), "rule": "THREE_FORMAL_CHECKPOINTS",
                             "text": "Q8 is judged on the commissioning, 72-hour and seven-day checkpoints; every intermediate out-of-band "
                                     "read is preserved and investigated"}),
    "T3": MappingProxyType({"status": "OPEN", "date": "2026-11-19", "rows": ("T3",), "rule": "BOUNDARY_ROWS_BY_HAND",
                            "classes": tuple(sorted(T3_CLASSES)),
                            "text": "the four classes were ruled 'by design' on 10 and 11 Nov (A80, A84); whether the whole window is graded by "
                                    "hand is the owner's open decision"}),
    "T2T4T7": MappingProxyType({"status": "OPEN", "date": "2026-11-19", "rows": ("T2", "T4", "T7"), "rule": "WHICH_RECORD_STANDS",
                                "text": "the default window end (NOT_PROVEN by one second) or the labelled variant ending at the last history "
                                        "point: the owner's open decision"}),
})


def _fin(x: Any) -> bool:
    return isinstance(x, (int, float)) and not isinstance(x, bool) and math.isfinite(x)


def _time(x: Any) -> datetime | None:
    if isinstance(x, datetime):
        return x if x.tzinfo is not None else None
    if isinstance(x, str):
        try:
            d = datetime.fromisoformat(x.replace("Z", "+00:00"))
        except ValueError:
            return None
        return d if d.tzinfo is not None else None
    return None


def _iso(d: datetime) -> str:
    return d.astimezone(timezone.utc).isoformat().replace("+00:00", "Z")


def _ev(row: Mapping) -> Mapping:
    e = row.get("evidence")
    return e if isinstance(e, Mapping) else {}


def _out(row: Mapping, regraded: str, status: str, ref: str | None, notes: Sequence[str], extra: Mapping | None = None) -> dict:
    d = {"id": row.get("id"), "as_graded": row.get("result"), "regraded": regraded, "status": status, "ruling": ref,
         "notes": list(notes)}
    if extra:
        d["detail"] = dict(extra)
    return d


# ---------------------------------------------------------------- row rules

def _q8(row: Mapping, ctx: Mapping) -> dict:
    ev = _ev(row)
    diffs, band = ev.get("diffs_pct"), ev.get("band_pct")
    cps = ctx.get("q8_checkpoints")
    notes = ["owner ruling A11 (20 Nov): the three formal checkpoints decide; every intermediate out-of-band read stays under investigation"]
    if not isinstance(diffs, (list, tuple)) or not _fin(band) or band <= 0 or not isinstance(cps, Mapping):
        return _out(row, "NOT_PROVEN", NOT_ASSESSED, "A11", notes + ["the learned-capacity reads, the band or the checkpoint times were not supplied"])
    reads = []
    for r in diffs:
        if isinstance(r, (list, tuple)) and len(r) >= 3 and _time(r[0]) is not None and _fin(r[2]):
            reads.append((_time(r[0]), float(r[2])))
    outside = [{"at": _iso(t), "diff_pct": d} for t, d in reads if abs(d) > band]
    detail: dict = {"band_pct": band, "reads": len(reads), "daily_reads_outside": outside, "checkpoints": {}}
    verdicts = []
    for name in ("commissioning", "h72", "d7"):
        want = _time(cps.get(name))
        if want is None or not reads:
            detail["checkpoints"][name] = {"read": None, "verdict": "NOT_PROVEN"}
            verdicts.append("NOT_PROVEN")
            continue
        t, d = min(reads, key=lambda x: abs((x[0] - want).total_seconds()))
        if abs((t - want).total_seconds()) > Q8_CHECKPOINT_TOL_S:
            detail["checkpoints"][name] = {"read": None, "verdict": "NOT_PROVEN"}
            verdicts.append("NOT_PROVEN")
            continue
        v = "PASS" if abs(d) <= band else "FAIL"
        detail["checkpoints"][name] = {"read": _iso(t), "diff_pct": d, "verdict": v}
        verdicts.append(v)
    final = "FAIL" if "FAIL" in verdicts else ("NOT_PROVEN" if "NOT_PROVEN" in verdicts else "PASS")
    if outside:
        notes.append(f"{len(outside)} intermediate daily read(s) lie outside the band: preserved and under investigation, not part of the verdict")
    if row.get("result") == "FAIL" and final == "PASS":
        notes.append("judged on every daily read the original grade is FAIL and stays visible")
    return _out(row, final, RULED, "A11", notes, detail)


def _t3(row: Mapping, ctx: Mapping) -> dict:
    ev = _ev(row)
    count = ev.get("input_expiring_count")
    rows = ctx.get("t3_rows") if isinstance(ctx.get("t3_rows"), (list, tuple)) else ev.get("input_expiring_while_polls_move")
    bounds = ctx.get("t3_boundaries") if isinstance(ctx.get("t3_boundaries"), Mapping) else {}
    notes = ["owner rulings A80 and A84 (10 and 11 Nov) called four classes of boundary row 'by design'; grading the whole window by hand is OPEN"]
    if row.get("result") != "FAIL":
        return _out(row, str(row.get("result")), AS_GRADED, None, ["not a FAIL as graded: nothing to re-grade"])
    if not bounds:
        return _out(row, "FAIL", NOT_ASSESSED, "T3", notes + ["the boundary times were not supplied: FAIL as graded stands"],
                    {"count": count, "classified": 0, "complete": False})
    parsed = []
    for r in rows or ():
        if isinstance(r, (list, tuple)) and len(r) >= 2 and _time(r[0]) is not None and isinstance(r[1], str):
            parsed.append((_time(r[0]), r[1]))
    by_design, other = [], []
    for t, item in parsed:
        kind = T3_CLASSES.get(item)
        cand = [_time(b) for b in (bounds.get(kind) or ())] if kind else []
        hit = any(b is not None and timedelta(0) < (b - t) <= timedelta(seconds=T3_BOUNDARY_LEAD_S) for b in cand)
        (by_design if hit else other).append({"at": _iso(t), "item": item})
    complete = _fin(count) and len(parsed) == int(count) and int(count) > 0
    detail = {"count": count, "classified": len(parsed), "by_design": len(by_design), "other": other[:10], "complete": complete,
              "stale_minutes": ev.get("stale_minutes"), "publish_gaps_over_300s": len(ev.get("publish_gaps_over_300s") or ())}
    if other or (_fin(ev.get("stale_minutes")) and ev.get("stale_minutes") > 0) or ev.get("publish_gaps_over_300s"):
        return _out(row, "FAIL", RULED, "T3", notes + ["a row outside the four classes, a stale minute or a publish gap exists: FAIL stands"], detail)
    if not complete:
        return _out(row, "FAIL", NOT_ASSESSED, "T3", notes + ["the full row list was not supplied: FAIL as graded stands"], detail)
    return _out(row, "FAIL", OWNER_DECISION, "T3",
                notes + [f"all {len(by_design)} rows are explained by the four classes with 0 stale minutes: shown as 'by hand: explained'; the "
                         "grade is the owner's decision, not made here"], detail)


def _t247(row: Mapping, variant: Mapping | None) -> dict:
    notes = ["the owner's decision on which record stands for T2, T4 and T7 is OPEN: both readings are shown"]
    if variant is None:
        return _out(row, str(row.get("result")), NOT_ASSESSED, "T2T4T7", notes + ["no labelled variant was supplied"])
    v = variant.get("result")
    if v == row.get("result"):
        return _out(row, str(v), AS_GRADED, "T2T4T7", ["default and variant agree"])
    return _out(row, str(row.get("result")), OWNER_DECISION, "T2T4T7", notes, {"default": row.get("result"), "variant": v})


def _q23(row: Mapping, ctx: Mapping) -> dict:
    """Q2 and Q3 (A1, A3): never a PASS on fewer than seven complete graded days; the figures on the days present stay supporting only."""
    res = str(row.get("result"))
    days = ctx.get("q23_days")
    notes = [RULINGS["A1"]["text"], RULINGS["A3"]["text"]]
    if res == "PASS" and not (_fin(days) and days >= 7):
        return _out(row, "NOT_PROVEN", RULED, "A1", notes + ["a PASS on fewer than seven complete days (or an unknown number) is not recorded"])
    return _out(row, res, RULED, "A1", notes)


def _q4(row: Mapping) -> dict:
    """Q4 (A6): stays NOT_PROVEN until the helper evidence exists. There is no switch here for 'accept helper missing'."""
    res = str(row.get("result"))
    out = res if res == "FAIL" else "NOT_PROVEN"
    return _out(row, out, RULED, "A6", [RULINGS["A6"]["text"], RULINGS["A8"]["text"]])


def _q7(row: Mapping) -> dict:
    res = str(row.get("result"))
    out = "UNCERTAIN" if res in ("PASS", "UNCERTAIN") else res
    return _out(row, out, RULED, "A9", [RULINGS["A9"]["text"], RULINGS["A8"]["text"]])


def _q9(row: Mapping) -> dict:
    res = str(row.get("result"))
    out = "PASS (provisional, assumed band)" if res == "PASS" else res
    return _out(row, out, RULED, "A10", [RULINGS["A10"]["text"]])


def regrade(rows: Sequence[Mapping], *, context: Mapping | None = None, variant_rows: Sequence[Mapping] | None = None) -> dict:
    """The re-graded table. `rows` is the grade's `rows` list ({id, result, summary, evidence}); `context` may carry
    `q8_checkpoints` ({commissioning, h72, d7} ISO times), `t3_rows` (the full [time, item] list) and `t3_boundaries`
    ({local_midnight, window_start, window_end}: lists of ISO times); `variant_rows` is the labelled-variant grade's rows. Never raises:
    a malformed row is listed as NOT_ASSESSED."""
    ctx = context if isinstance(context, Mapping) else {}
    variants = {r.get("id"): r for r in (variant_rows or ()) if isinstance(r, Mapping)}
    out_rows = []
    for row in rows if isinstance(rows, (list, tuple)) else ():
        if not isinstance(row, Mapping) or not isinstance(row.get("id"), str):
            out_rows.append({"id": None, "as_graded": None, "regraded": None, "status": NOT_ASSESSED, "ruling": None, "notes": ["malformed row"]})
            continue
        rid = row["id"]
        try:
            if rid == "Q8":
                out = _q8(row, ctx)
            elif rid == "T3":
                out = _t3(row, ctx)
            elif rid in ("T2", "T4", "T7"):
                out = _t247(row, variants.get(rid))
            elif rid in ("Q2", "Q3"):
                out = _q23(row, ctx)
            elif rid == "Q4":
                out = _q4(row)
            elif rid == "Q7":
                out = _q7(row)
            elif rid == "Q9":
                out = _q9(row)
            else:
                out = _out(row, str(row.get("result")), AS_GRADED, None, [])
        except Exception:  # noqa: BLE001 - one row never takes the table down; nothing of the row is kept
            out = _out(row, str(row.get("result")), NOT_ASSESSED, None, ["the row could not be re-graded"])
        out_rows.append(out)
    open_rows = [r["id"] for r in out_rows if r["status"] == OWNER_DECISION]
    fails = [r["id"] for r in out_rows if str(r["regraded"]).startswith("FAIL")]
    return {"schema": SCHEMA, "version": REGRADE_VERSION, "acceptance_claimed": False, "no_threshold_changed": True,
            "rows": out_rows, "owner_decision_required": open_rows, "failing": fails,
            "overall": "NOT ACCEPTED" if fails else "NOT SETTLED",
            "rulings": {k: {"status": v["status"], "date": v["date"], "rule": v["rule"]} for k, v in RULINGS.items()}}


# ---------------------------------------------------------------- T11 (gradable once PR-7 is live)

def grade_t11(cycles: Sequence[Mapping], *, pr7_live_at: Any, tz: Any, now: datetime) -> dict:
    """T11: the import table accepted and fresh after each next-day publication, over three whole publication windows.

    `cycles` are the computed-or-not cycle records {t: ISO time, computed: bool, codes: [import table codes]}. A publication window runs
    from one local T11_PUBLICATION_LOCAL to the next. Only COMPUTED cycles count (A45). In a window, cycles BEFORE the publication
    must carry TARIFF_VERIFIED or TARIFF_COVERAGE_SHORT, cycles AT or AFTER it must carry TARIFF_VERIFIED; the cheap-run codes that stand
    beside TARIFF_VERIFIED describe the tariff's shape and are no fault (A47). NOT_GRADED until PR-7 is live and three whole windows
    after it have ended by `now`. `tz` is a tzinfo of the site's zone."""
    pr7 = _time(pr7_live_at)
    if pr7 is None or not isinstance(now, datetime) or now.tzinfo is None:
        return {"id": "T11", "result": "NOT_GRADED", "reason": "PR7_NOT_LIVE", "windows": []}
    h, m = T11_PUBLICATION_LOCAL
    local_pr7 = pr7.astimezone(tz)
    first = local_pr7.replace(hour=h, minute=m, second=0, microsecond=0)
    if first < local_pr7:
        first += timedelta(days=1)
    edges = []
    k = 0
    while True:
        e = (first + timedelta(days=k)).replace(hour=h, minute=m)   # wall clock kept across a change of clocks
        edges.append(e)
        if e.astimezone(timezone.utc) > now.astimezone(timezone.utc) or len(edges) > 60:
            break
        k += 1
    whole = [(edges[i], edges[i + 1]) for i in range(len(edges) - 1) if edges[i + 1].astimezone(timezone.utc) <= now.astimezone(timezone.utc)]
    if len(whole) < T11_WINDOWS_REQUIRED:
        return {"id": "T11", "result": "NOT_GRADED", "reason": "FEWER_THAN_THREE_WHOLE_WINDOWS", "windows": len(whole)}
    parsed = [(_time(c.get("t")), bool(c.get("computed")), c.get("codes") if isinstance(c.get("codes"), (list, tuple)) else [])
              for c in cycles if isinstance(c, Mapping)]
    wins, faults_total = [], 0
    pub_minutes = h * 60 + m
    for ws, we in whole[:T11_WINDOWS_REQUIRED]:
        faults, computed = [], 0
        for t, comp, codes in parsed:
            if t is None or not comp or not (ws.astimezone(timezone.utc) <= t.astimezone(timezone.utc) < we.astimezone(timezone.utc)):
                continue
            computed += 1
            lt = t.astimezone(tz)
            after = lt.hour * 60 + lt.minute >= pub_minutes          # from the publication on the table must be verified
            ok = "TARIFF_VERIFIED" in codes or (not after and "TARIFF_COVERAGE_SHORT" in codes)
            if not ok:
                faults.append(_iso(t))
        wins.append({"from": _iso(ws), "to": _iso(we), "computed_cycles": computed, "faults": len(faults), "first_fault": faults[:1]})
        faults_total += len(faults)
    if any(w["computed_cycles"] == 0 for w in wins):
        return {"id": "T11", "result": "NOT_PROVEN", "reason": "A_WINDOW_HAS_NO_COMPUTED_CYCLE", "windows": wins}
    return {"id": "T11", "result": "PASS" if faults_total == 0 else "FAIL", "reason": None, "windows": wins}
