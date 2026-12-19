#!/usr/bin/env python3
"""Isolated-instance suite of tools/ha_stats/ha_stats.py against a REAL Home Assistant (SYNTHETIC statistics; never a live system; not part of CI).

Run it inside a network namespace with only loopback (the harness refuses otherwise), with the isolated install's python:
    unshare -rn /bin/bash -c 'ip link set lo up; exec <venv>/bin/python -B tools/ha_stats/iso/iso_suite.py --config <lane config dir> --scenario history'
The lane's config directory holds the isolated instance (the canonical telemetry package as the only ECCO package, so the six alias counters are REAL template
sensors of the real engine) and its test token. The suite starts and stops the instance itself, by pid.

  history  A1 six pairs end to end (plan, apply, verify, second run, the chart's own queries on old and new id), A2 gaps, A3 a UTC-free two-year range with a
           leap year and both London clock changes, A4 refusals (unit, falling sum, negative sum, missing source), A5 partly overlapping ranges, A6 a crash
           (SIGKILL) and a graceful restart in the middle of an import, A7 the Energy dashboard (preferences and sums), A8 rollback
  year     A3 alone (run it on an instance whose time zone is UTC: the DST-free two-year range)
  live     B  the alias compiles live while history is imported: the measured discontinuity, the bridge, continuity after it, a restart, the rollback
"""

from __future__ import annotations

import argparse
import io
import json
import os
import sys
import time
import traceback

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import iso_lib as L  # noqa: E402

M = L.load_tool_default()
H = M.HOUR_MS
RES: list[tuple[str, bool, str]] = []
RAW_FMT = "sensor.ecco_clock_dongle_ecco_total_{}"
PAIRS = [(t, "sensor." + r) for t, r in M.PRESET_ECCO_ENERGY]          # (alias, raw)
ALIASES = [t for t, _ in PAIRS]
RAWS = [r for _, r in PAIRS]


def check(name: str, cond: bool, detail: str = "") -> None:
    RES.append((name, bool(cond), detail))
    print(("  PASS  " if cond else "  FAIL  ") + name + ("" if cond else f" - {detail}"), flush=True)


def meta(sid: str, unit: str = "kWh", unit_class: str | None = "energy") -> dict:
    return {"has_mean": False, "mean_type": 0, "has_sum": True, "name": None, "source": "recorder", "statistic_id": sid, "unit_class": unit_class, "unit_of_measurement": unit}


def series(start_iso: str, hours: int, per, state0: float = 9000.0, skip=(), sum0: float = 0.0) -> list[dict]:
    t0 = M.parse_iso_ms(start_iso)
    out, s = [], sum0
    for i in range(hours):
        s += per(i)
        if i in skip:
            continue
        out.append({"start": t0 + i * H, "state": state0 + s, "sum": s})
    return out


def put(ha, sid: str, rows: list[dict], unit: str = "kWh", unit_class: str | None = "energy", chunk: int = 400) -> None:
    for i in range(0, len(rows), chunk):
        ha.import_rows(meta(sid, unit, unit_class), rows[i:i + chunk])
        if not M.wait_rows(ha, sid, rows[i:i + chunk], 60):
            raise RuntimeError(f"seeding {sid} not readable")


def wipe(ha, ids) -> None:
    for sid in ids:
        ha.clear_all(sid)


def day_pattern(i: int) -> float:
    h = i % 24
    return 0.2 + (0.9 if 7 <= h <= 21 else 0.0) + 0.05 * ((i // 24) % 7)


class Env:
    def __init__(self, inst):
        self.inst = inst

    def ws(self):
        return self.inst.transport()

    def tool(self, argv, hook=None):
        out, err = io.StringIO(), io.StringIO()
        base = ["--url", f"http://127.0.0.1:{self.inst.port}", "--token-file", os.path.join(self.inst.cfg, ".iso_token")]
        code = M.main([argv[0]] + base + argv[1:], environ={}, out=out, err=err, hook=hook)
        return code, out.getvalue(), err.getvalue()

    def plan_digest(self, extra):
        code, out, err = self.tool(["plan", "--json", *extra])
        js = json.loads(out) if out.strip().startswith("{") else None
        return code, js, err

    def apply(self, extra, backup, hook=None):
        code, js, err = self.plan_digest(extra)
        if js is None or code != 0:
            return code, "", err
        return self.tool(["apply", "--yes-write", "--confirm-digest", js["digest"], "--backup-dir", backup, *extra], hook=hook)


def chart_replay(env, ha, qp: dict, raw_ids: dict, alias_ids: dict, label: str) -> dict:
    """Send the chart's own statistic queries (period, types, start and end exactly as the card sends them) for the old and the new id and compare."""
    res = {}
    for pid, spec in qp.items():
        for m in spec["messages"]:
            if m["type"] != "recorder/statistics_during_period" or m["name"] not in ("change", "dayChange", "splitDay"):
                continue
            a, b = {}, {}
            for key, sid in (("raw", raw_ids["solar"]), ("alias", alias_ids["solar"])):
                msg = {"type": "recorder/statistics_during_period", "start_time": m["start_time"], "end_time": m["end_time"], "statistic_ids": [sid], "period": m["period"], "types": m["types"]}
                rows = ha.call(msg).get(sid, [])
                (a if key == "raw" else b)["rows"] = rows
            end_ms = M.parse_iso_ms(spec["end"])
            beyond_raw = [r for r in a["rows"] if r["start"] >= end_ms]
            res[pid] = {"rows_raw": len(a["rows"]), "rows_alias": len(b["rows"]), "beyond_period_end_raw": len(beyond_raw),
                        "same": [round(r["change"], 6) for r in a["rows"]] == [round(r["change"], 6) for r in b["rows"]] if a["rows"] and b["rows"] else None}
    return res


# =============================================================================================================================
def section_year(env: Env, ha, qp, backup_root: str, now_h: int) -> None:
    """A3: two years of hourly rows (a leap year, the 2026 clock-change dates), imported, verified, compared with the chart's own queries."""
    A, R = ALIASES[0], RAWS[0]
    print("[A3] a two-year range: a leap year (2024) and the dates of the 2026 clock changes (the zone is whatever the instance is set to)")
    wipe(ha, [A, R])
    y_first = "2023-12-31T00:00:00+00:00"
    y_hours = int((now_h - M.parse_iso_ms(y_first)) // H)                 # to the last complete hour: the chart's "today", "week", ... periods have data too
    t0 = time.time()
    put(ha, R, series(y_first, y_hours, day_pattern, state0=1000.0), chunk=800)
    print(f"      seeded {y_hours} hourly rows in {time.time() - t0:.0f} s")
    bk3 = os.path.join(backup_root, "A3")
    os.makedirs(bk3, exist_ok=True)
    code, out, err = env.apply(["--pair", f"{A}={R}", "--chunk", "800"], bk3)
    check("A3 apply of two years exits 0", code == 0, err)
    check("A3 every hour present (no row lost or invented)", len(ha.rows(A, 0, None, "hour", ("sum",))) == y_hours)

    def periods(sid, a, b, period):
        return {r["start"]: r["change"] for r in ha.rows(sid, M.parse_iso_ms(a), M.parse_iso_ms(b) - 1, period, ("change",))}
    m_a, m_r = periods(A, "2024-01-01T00:00:00+00:00", "2025-01-01T00:00:00+00:00", "month"), periods(R, "2024-01-01T00:00:00+00:00", "2025-01-01T00:00:00+00:00", "month")
    check("A3 the twelve months of 2024 equal the source's (29 February included)", len(m_a) == 12 and all(abs(m_a[k] - m_r[k]) < 1e-6 for k in m_r))
    feb = ha.rows(A, M.parse_iso_ms("2024-02-01T00:00:00+00:00"), M.parse_iso_ms("2024-03-01T00:00:00+00:00"), "hour", ("sum",))
    check("A3 February 2024 has 696 hourly rows", len(feb) == 696)
    d_a, d_r = periods(A, "2026-03-27T00:00:00+00:00", "2026-03-31T00:00:00+00:00", "day"), periods(R, "2026-03-27T00:00:00+00:00", "2026-03-31T00:00:00+00:00", "day")
    check("A3 the 23 hour day (29 March 2026) and its neighbours equal the source's", len(d_a) >= 4 and all(abs(d_a[k] - d_r[k]) < 1e-6 for k in d_r))
    d_a, d_r = periods(A, "2026-10-24T00:00:00+00:00", "2026-10-28T00:00:00+00:00", "day"), periods(R, "2026-10-24T00:00:00+00:00", "2026-10-28T00:00:00+00:00", "day")
    check("A3 the 25 hour day (25 October 2026) and its neighbours equal the source's", len(d_a) >= 4 and all(abs(d_a[k] - d_r[k]) < 1e-6 for k in d_r))
    y_a, y_r = periods(A, "2025-01-01T00:00:00+00:00", "2026-01-01T00:00:00+00:00", "month"), periods(R, "2025-01-01T00:00:00+00:00", "2026-01-01T00:00:00+00:00", "month")
    check("A3 the months of 2025 equal the source's (the year view)", len(y_a) >= 12 and all(abs(y_a[k] - y_r[k]) < 1e-6 for k in y_r if k < M.parse_iso_ms("2026-01-01T00:00:00+00:00")))
    if qp:
        res = chart_replay(env, ha, qp, {"solar": R}, {"solar": A}, "A3")
        print("      chart replay on the two-year data (old id vs new id):", json.dumps(res, sort_keys=True))
        check("A3 the chart's own queries give the same rows for the old and the new id, Last year included", all(v["same"] in (True, None) for v in res.values()) and res["lastyear"]["rows_alias"] > 0, str(res))
        check("A3 MEASURED: the chart ends every statistics query 1 ms before the period end, so all eight periods return 0 rows past the end of the period (Today, Yesterday, Week, Month, Year, Last year, a previous week, a previous month)", all(res[k]["beyond_period_end_raw"] == 0 for k in ("today", "yesterday", "week", "month", "year", "lastyear", "prev_week", "prev_month")), str({k: v["beyond_period_end_raw"] for k, v in res.items()}))
    code, out, err = env.tool(["verify", "--pair", f"{A}={R}"])
    check("A3 verify: complete with 2 years of month and day totals conserved", code == 0 and json.loads(out)["pairs"][A]["state"] == "complete" and json.loads(out)["pairs"][A]["conservation"]["month"]["compared"] >= 24, out[:300])
    env.tool(["rollback", "--run-dir", os.path.join(bk3, sorted(os.listdir(bk3))[0]), "--yes-write"])


def scenario_history(env: Env, qp: dict | None, backup_root: str) -> None:
    inst = env.inst
    t = env.ws()
    ha = M.Ha(t, allow_write=True)
    info = ha.config()
    print(f"Home Assistant {info['version']} {info['state']} time zone {info['time_zone']}; isolation proven by the harness")
    wipe(ha, ALIASES + RAWS)
    now_h = int(time.time() // 3600) * 3600 * 1000
    last_row = now_h - H                                         # the last complete hour
    N = 24 * 60
    first = last_row - (N - 1) * H
    first_iso = M.iso_utc(first)

    # ---------------------------------------------------------------------------------------------------------------- A1
    print("[A1] six pairs end to end on a real recorder")
    for k, (alias, raw) in enumerate(PAIRS):
        put(ha, raw, series(first_iso, N, lambda i, k=k: day_pattern(i) * (1 + k * 0.3), state0=9000.0 + 1000 * k))
    bk = os.path.join(backup_root, "A1")
    os.makedirs(bk, exist_ok=True)
    code, js, err = env.plan_digest(["--preset", "ecco-energy"])
    check("A1 plan (dry run) exits 0 and writes nothing", code == 0 and all(p["status"] == "OK" for p in js["plans"]), err + str(js and js["plans"][0]["reasons"]))
    check("A1 the aliases (real template sensors) have no statistics rows yet", all(not ha.rows(a, 0, None, "hour", ("sum",)) for a in ALIASES))
    code2, js2, _ = env.plan_digest(["--preset", "ecco-energy"])
    check("A1 the digest is stable between two dry runs", js["digest"] == js2["digest"])
    code, out, err = env.apply(["--preset", "ecco-energy"], bk)
    check("A1 apply exits 0", code == 0, err)
    rep = json.loads(out) if out.strip().startswith("{") else {}
    check("A1 1440 rows written to each of the six aliases", all(v == N for v in rep.get("written", {}).values()) and len(rep.get("written", {})) == 6, str(rep.get("written")))
    for alias, raw in PAIRS[:1]:
        a = ha.rows(alias, 0, None, "hour", ("state", "sum"))
        r = ha.rows(raw, 0, None, "hour", ("state", "sum"))
        check("A1 hourly change and state equal the raw counter's, hour for hour", len(a) == len(r) == N and all(abs((a[i]["sum"] - a[i - 1]["sum"]) - (r[i]["sum"] - r[i - 1]["sum"])) < 1e-9 and abs(a[i]["state"] - r[i]["state"]) < 1e-9 for i in range(1, N)))
    vs1 = t.call({"type": "recorder/validate_statistics"})
    print("      recorder/validate_statistics for the six aliases after the import (aliases unavailable, no live row):", {a: [i["type"] for i in vs1.get(a, [])] for a in ALIASES})
    md = ha.metadata(ALIASES[:1])[ALIASES[0]]
    check("A1 the alias metadata is what a live compile would write", md["has_sum"] and not md["has_mean"] and md["statistics_unit_of_measurement"] == "kWh" and md["source"] == "recorder" and md["unit_class"] == "energy" and md["mean_type"] == 0, str(md))
    code, out, err = env.tool(["verify", "--preset", "ecco-energy", "--run-dir", os.path.join(bk, sorted(os.listdir(bk))[0])])
    vj = json.loads(out)
    check("A1 verify: complete, day and month totals of the range equal the source's", code == 0 and all(p["state"] == "complete" and p["conservation"]["day"]["worst_abs_diff"] < 1e-6 and p["conservation"]["month"]["worst_abs_diff"] < 1e-6 for p in vj["pairs"].values()), out[:400])
    check("A1 verify: more than 50 days compared", all(p["conservation"]["day"]["compared"] >= 50 for p in vj["pairs"].values()))
    code, out, err = env.apply(["--preset", "ecco-energy"], bk)
    check("A1 a second run writes nothing", code == 0 and all(v == 0 for v in json.loads(out)["written"].values()), err + out[:200])
    code, js3, _ = env.plan_digest(["--preset", "ecco-energy"])
    check("A1 re-plan after the apply: all NOOP", all(p["status"] == "NOOP" for p in js3["plans"]))
    if qp:
        res = chart_replay(env, ha, qp, {"solar": RAWS[0]}, {"solar": ALIASES[0]}, "A1")
        print("      chart replay (old id vs new id):", json.dumps(res, sort_keys=True))
        check("A1 the chart's own queries give the same rows for the old and the new id", all(v["same"] in (True, None) for v in res.values()), str(res))
    # ------------------------------------------------------------------------------------------------------------------ A8 (rollback of A1)
    print("[A8] rollback of the A1 import on the real recorder")
    run_dir = os.path.join(bk, sorted(os.listdir(bk))[0])
    raw_counts = {r: len(ha.rows(r, 0, None, "hour", ("sum",))) for r in RAWS}
    code, out, err = env.tool(["rollback", "--run-dir", run_dir, "--yes-write", "--json"])
    check("A8 rollback exits 0", code == 0, err)
    check("A8 the six aliases have no statistics rows again", all(not ha.rows(a, 0, None, "hour", ("sum",)) for a in ALIASES))
    check("A8 the raw counters are untouched", all(len(ha.rows(r, 0, None, "hour", ("sum",))) == raw_counts[r] for r in RAWS))
    code, out, err = env.tool(["rollback", "--run-dir", run_dir, "--yes-write", "--json"])
    check("A8 a second rollback is harmless", code == 0, err)

    # ---------------------------------------------------------------------------------------------------------------- A2
    print("[A2] gaps")
    A, R = ALIASES[0], RAWS[0]
    wipe(ha, [A, R])
    put(ha, R, series(first_iso, N, day_pattern, skip=set(range(100, 103)) | set(range(500, 530))))
    code, js, err = env.plan_digest(["--pair", f"{A}={R}"])
    check("A2 a 30 hour gap is refused, the 3 hour gap only noted", code == 1 and js["plans"][0]["reasons"][0]["code"] == "GAP_TOO_LARGE" and len(js["plans"][0]["gaps"]) == 2, str(js and js["plans"][0]["reasons"]))
    bk2 = os.path.join(backup_root, "A2")
    os.makedirs(bk2, exist_ok=True)
    code, out, err = env.apply(["--pair", f"{A}={R}", "--allow-gaps"], bk2)
    ra, rr = ha.rows(A, 0, None, "hour", ("sum",)), ha.rows(R, 0, None, "hour", ("sum",))
    check("A2 with --allow-gaps: the rows that exist are copied, nothing invented, total energy conserved", code == 0 and len(ra) == len(rr) == N - 33 and abs(ra[-1]["sum"] - rr[-1]["sum"]) < 1e-9, err)
    day_a = ha.rows(A, first, last_row + H, "day", ("change",))
    day_r = ha.rows(R, first, last_row + H, "day", ("change",))
    check("A2 the day containing the 30 hour gap holds the gap's energy (lands in the next row) in both ids alike", [round(x["change"], 6) for x in day_a[3:]] == [round(x["change"], 6) for x in day_r[3:]])

    # ---------------------------------------------------------------------------------------------------------------- A3
    section_year(env, ha, qp, backup_root, now_h)

    # ---------------------------------------------------------------------------------------------------------------- A4
    print("[A4] refusals on the real recorder")
    wipe(ha, [A, R, ALIASES[1], RAWS[1], ALIASES[2], RAWS[2], ALIASES[3], RAWS[3], "sensor.probe_target_mwh"])
    # unit mismatch: the source is stored in Wh
    put(ha, RAWS[1], series(first_iso, 200, lambda i: 1000.0), unit="Wh")
    code, js, err = env.plan_digest(["--pair", f"{ALIASES[1]}={RAWS[1]}"])
    check("A4 a source stored in Wh is refused (UNIT_MISMATCH)", code == 1 and js["plans"][0]["reasons"][0]["code"] == "UNIT_MISMATCH", str(js and js["plans"][0]["reasons"]))
    # a target stored in MWh
    put(ha, RAWS[2], series(first_iso, 200, lambda i: 1.0))
    mwh = "sensor.probe_target_mwh"                      # not an entity, so Home Assistant does not convert it on reading
    put(ha, mwh, series(first_iso, 5, lambda i: 0.001), unit="MWh")
    code, js, err = env.plan_digest(["--pair", f"{mwh}={RAWS[2]}"])
    check("A4 a target stored in MWh is refused (UNIT_MISMATCH)", code == 1 and any(r["code"] == "UNIT_MISMATCH" for r in js["plans"][0]["reasons"]), str(js and js["plans"][0]["reasons"]))
    # falling sum in the source
    rows = series(first_iso, 200, lambda i: 1.0)
    for r in rows[120:]:
        r["sum"] -= 80.0
    put(ha, RAWS[3], rows)
    code, js, err = env.plan_digest(["--pair", f"{ALIASES[3]}={RAWS[3]}"])
    check("A4 a source whose sum falls (a cleared statistic) is refused (SOURCE_SUM_DECREASES)", code == 1 and js["plans"][0]["reasons"][0]["code"] == "SOURCE_SUM_DECREASES", str(js and js["plans"][0]["reasons"]))
    code, js, err = env.plan_digest(["--pair", f"{ALIASES[3]}={RAWS[3]}", "--until", M.iso_utc(first + 120 * H)])
    check("A4 the same source limited to the hours before the fall is accepted", code == 0, str(js and js["plans"][0]["reasons"]))
    # negative sum already in the target, before the range
    wipe(ha, [ALIASES[3]])
    put(ha, ALIASES[3], [{"start": first - H, "state": 5.0, "sum": -30.0}])
    code, js, err = env.plan_digest(["--pair", f"{ALIASES[3]}={RAWS[3]}", "--until", M.iso_utc(first + 120 * H)])
    check("A4 a negative sum before the range is refused (NEGATIVE_SUM)", code == 1 and any(r["code"] == "NEGATIVE_SUM" for r in js["plans"][0]["reasons"]), str(js and js["plans"][0]["reasons"]))
    code, js, err = env.plan_digest(["--pair", f"sensor.ecco_energy_nothing_total=sensor.ecco_clock_dongle_ecco_total_nothing"])
    check("A4 a source without statistics is refused (SOURCE_MISSING)", code == 1 and js["plans"][0]["reasons"][0]["code"] == "SOURCE_MISSING")
    wipe(ha, [ALIASES[1], RAWS[1], mwh, RAWS[2], ALIASES[3], RAWS[3]])

    # ---------------------------------------------------------------------------------------------------------------- A5
    print("[A5] partly overlapping ranges: the target already has its own rows")
    wipe(ha, [A, R])
    put(ha, R, series(first_iso, N, day_pattern))
    live_from = first + 40 * 24 * H
    raw_rows = {r["start"]: r for r in ha.rows(R, 0, None, "hour", ("state", "sum"))}
    s, live_rows = 0.0, []
    for i, k in enumerate(range(live_from, live_from + 5 * 24 * H, H)):
        s += (raw_rows[k]["sum"] - raw_rows[k - H]["sum"]) + (0.03 if i % 2 else -0.03)
        live_rows.append({"start": k, "state": raw_rows[k]["state"] + 0.02, "sum": s})
    put(ha, A, live_rows)
    before_live = ha.rows(A, live_from, live_from + 5 * 24 * H, "hour", ("state", "sum"))
    bk5 = os.path.join(backup_root, "A5")
    os.makedirs(bk5, exist_ok=True)
    code, out, err = env.apply(["--pair", f"{A}={R}"], bk5)
    check("A5 apply with live rows inside the range exits 0", code == 0, err)
    check("A5 the target's own rows are byte-for-byte what they were", ha.rows(A, live_from, live_from + 5 * 24 * H, "hour", ("state", "sum")) == before_live)
    check("A5 exactly the 960 hours before the live rows were imported", len([r for r in ha.rows(A, 0, live_from, "hour", ("sum",))]) == 40 * 24)
    env.tool(["rollback", "--run-dir", os.path.join(bk5, sorted(os.listdir(bk5))[0]), "--yes-write"])
    check("A5 rollback removed the 960 imported hours and kept the target's own 120 rows", len(ha.rows(A, 0, None, "hour", ("sum",))) == 120 and ha.rows(A, live_from, live_from + 5 * 24 * H, "hour", ("state", "sum")) == before_live)
    wipe(ha, [A, R])

    # ---------------------------------------------------------------------------------------------------------------- A6
    print("[A6] a crash and a graceful restart in the middle of an import")
    put(ha, R, series(first_iso, N, day_pattern))
    for mode in ("kill", "graceful"):
        wipe(ha, [A])
        bk6 = os.path.join(backup_root, "A6" + mode)
        os.makedirs(bk6, exist_ok=True)

        def hook(where, tgt, i, mode=mode):
            if where == "before_chunk" and i == 3:
                (inst.kill9 if mode == "kill" else inst.stop)()
        code, out, err = env.apply(["--pair", f"{A}={R}", "--chunk", "200"], bk6, hook=hook)
        check(f"A6 {mode}: the import is reported interrupted (exit 5)", code == 5, f"{code} {err}")
        inst.start()
        inst.wait_running()
        t2 = env.ws()
        ha2 = M.Ha(t2, allow_write=True)
        n_mid = len(ha2.rows(A, 0, None, "hour", ("sum",)))
        check(f"A6 {mode}: after the restart the three confirmed chunks (600 rows) are there, nothing more, nothing torn", n_mid == 600, str(n_mid))
        code, out, err = env.apply(["--pair", f"{A}={R}", "--chunk", "200"], bk6)
        rows_a = ha2.rows(A, 0, None, "hour", ("state", "sum"))
        rows_r = ha2.rows(R, 0, None, "hour", ("state", "sum"))
        check(f"A6 {mode}: the same command again resumes and completes", code == 0 and len(rows_a) == N and json.loads(out)["written"][A] == N - 600, err)
        check(f"A6 {mode}: the resumed series is one series (hourly changes equal the source's, no seam)", all(abs((rows_a[i]["sum"] - rows_a[i - 1]["sum"]) - (rows_r[i]["sum"] - rows_r[i - 1]["sum"])) < 1e-9 for i in range(1, N)))
        t2.close()
        t = env.ws()
        ha = M.Ha(t, allow_write=True)

    # ---------------------------------------------------------------------------------------------------------------- A7
    print("[A7] the Energy dashboard: preferences and sums")
    wipe(ha, ALIASES + RAWS)
    for k, (alias, raw) in enumerate(PAIRS):
        put(ha, raw, series(first_iso, N, lambda i, k=k: day_pattern(i) * (1 + k * 0.3), state0=9000.0 + 1000 * k))

    def save_prefs(sources):
        t.call({"type": "energy/save_prefs", "energy_sources": sources, "device_consumption": []})

    def dash_total(ids):
        tot = 0.0
        for sid in ids:
            rows = ha.rows(sid, last_row - 30 * 24 * H, last_row + H, "day", ("change",))
            tot += sum(r["change"] for r in rows)
        return round(tot, 6)
    raw_prefs = [{"type": "grid", "stat_energy_from": RAWS[4], "stat_energy_to": RAWS[5]},       # the 2026.12 flat form, as the live export of 13 Dec shows
                 {"type": "solar", "stat_energy_from": RAWS[0], "config_entry_solar_forecast": None},
                 {"type": "battery", "stat_energy_from": RAWS[3], "stat_energy_to": RAWS[2]}]
    save_prefs(raw_prefs)
    prefs = ha.energy_prefs()
    check("A7 the preferences name the raw counters (as on the live system since 13 Dec)", {RAWS[0], RAWS[4], RAWS[5], RAWS[2], RAWS[3]} <= M.collect_stat_ids(prefs), str(M.collect_stat_ids(prefs)))
    solar_before = dash_total([RAWS[0]])
    bk7 = os.path.join(backup_root, "A7")
    os.makedirs(bk7, exist_ok=True)
    code, out, err = env.apply(["--preset", "ecco-energy"], bk7)
    check("A7 raw counters in the dashboard, aliases not: apply goes ahead", code == 0, err)
    check("A7 the Energy dashboard's snapshot (day changes of every source it names, 60 days) is unchanged by the import", json.loads(out)["energy_snapshot_equal"] is True)
    check("A7 the dashboard's solar total over 30 days is unchanged", dash_total([RAWS[0]]) == solar_before)
    both = raw_prefs + [{"type": "solar", "stat_energy_from": ALIASES[0], "config_entry_solar_forecast": None}]
    save_prefs(both)
    doubled = dash_total([RAWS[0], ALIASES[0]])
    check("A7 if the dashboard names BOTH ids the solar total doubles (the double count the tool must prevent)", abs(doubled - 2 * solar_before) < 1e-6, f"{doubled} vs 2x{solar_before}")
    run_dir = os.path.join(bk7, sorted(os.listdir(bk7))[0])
    env.tool(["rollback", "--run-dir", run_dir, "--yes-write"])
    code, js, err = env.plan_digest(["--preset", "ecco-energy"])
    check("A7 plan with both ids in the dashboard is refused (DOUBLE_COUNT_RISK)", code == 1 and any(r["code"] == "DOUBLE_COUNT_RISK" for r in js["refusals"]), str(js and js["refusals"]))
    code, out, err = env.apply(["--preset", "ecco-energy"], bk7)
    check("A7 apply is refused too and nothing was written", code == 1 and all(not ha.rows(a, 0, None, "hour", ("sum",)) for a in ALIASES))
    save_prefs([{"type": "solar", "stat_energy_from": ALIASES[0], "config_entry_solar_forecast": None}])
    code, js, err = env.plan_digest(["--preset", "ecco-energy"])
    check("A7 only the alias in the dashboard: a warning, apply needs the acceptance", code == 0 and any(w["code"] == "ENERGY_DASHBOARD_CHANGES" for w in js["warnings"]))
    code, out, err = env.apply(["--preset", "ecco-energy"], bk7)
    check("A7 apply without the acceptance is refused", code == 1 and all(not ha.rows(a, 0, None, "hour", ("sum",)) for a in ALIASES), err)
    t.call({"type": "energy/save_prefs", "energy_sources": [], "device_consumption": []})
    wipe(ha, ALIASES + RAWS)
    t.close()


# =============================================================================================================================
def scenario_year(env: Env, qp: dict | None, backup_root: str) -> None:
    t = env.ws()
    ha = M.Ha(t, allow_write=True)
    info = ha.config()
    print(f"Home Assistant {info['version']} {info['state']} time zone {info['time_zone']}; isolation proven by the harness")
    wipe(ha, ALIASES + RAWS)
    section_year(env, ha, qp, backup_root, int(time.time() // 3600) * 3600 * 1000)
    wipe(ha, ALIASES + RAWS)
    t.close()


def ha_now(inst) -> str:
    st, txt = inst.rest("POST", "/api/template", {"template": "{{ utcnow().strftime('%Y-%m-%dT%H:%M:%S+00:00') }}"})
    return txt.strip()


def scenario_live(env: Env, backup_root: str, clock: str) -> None:
    """B. The real alias template sensors compile live (5 minute rows from the sensor's own chain) while history is imported."""
    inst = env.inst
    t = env.ws()
    ha = M.Ha(t, allow_write=True)
    A, R = ALIASES[0], RAWS[0]
    print("[B] the alias compiles live; import the history; measure the join")
    clk = M.parse_iso_ms(ha_now(inst))
    check("B Home Assistant's clock is the shifted clock", abs(clk - M.parse_iso_ms(clock)) < 180000, f"{M.iso_utc(clk)} vs {clock}")
    day = clk - clk % (24 * H)
    first = day - 13 * 24 * H
    cur_hour = clk - clk % H
    hours = int((cur_hour + H - first) // H)                       # rows up to AND INCLUDING the current hour (the raw counter's own row for the live hour exists)
    wipe(ha, ALIASES + RAWS)
    state0 = 9000.0
    put(ha, R, series(M.iso_utc(first), hours, lambda i: 1.0, state0=state0))
    raw_state_end_prev = state0 + (hours - 1)                      # the counter at the end of the hour before the current one
    t.close()
    # feed the raw counters: they rise 0.01 kWh every 20 s of the shifted clock; the alias template sensors follow at once
    cnt = {"v": raw_state_end_prev + 0.2}

    def feed():
        for sid in RAWS:
            inst.set_state(sid, round(cnt["v"], 3), {"unit_of_measurement": "kWh", "device_class": "energy"})
        cnt["v"] += 0.01
    for _ in range(3):
        feed()
        time.sleep(1.0)
    stt = inst.rest("GET", "/api/states/" + A)[1]
    check("B the alias sensor is live: unit kWh, state class total_increasing, state follows the raw counter to 0.1", stt["attributes"].get("state_class") == "total_increasing" and stt["attributes"].get("unit_of_measurement") == "kWh" and abs(float(stt["state"]) - round(cnt["v"] - 0.05, 1)) <= 0.11, str(stt)[:200])
    # wait for the first 5 minute row of the alias (compiled at xx:x5:10 of the shifted clock)
    t = env.ws()
    ha = M.Ha(t, allow_write=True)
    deadline = time.time() + 480
    while time.time() < deadline:
        feed()
        rows5 = ha.rows(A, first, None, "5minute", ("state", "sum"))
        if rows5:
            break
        time.sleep(20.0)
    check("B the alias has its first 5 minute row", bool(rows5))
    print("      first 5 minute rows:", [(M.iso_utc(r["start"])[11:16], round(r["state"], 2), round(r["sum"], 3)) for r in rows5[:3]])
    check("B the first live row starts a NEW chain: its sum is only the change inside its own 5 minutes (here under 1 kWh), not a continuation of anything imported (MEASURED)", 0.0 <= rows5[0]["sum"] < 1.0, str(rows5[0]))
    bk = os.path.join(backup_root, "B")
    os.makedirs(bk, exist_ok=True)
    now_arg = ["--now", ha_now(inst)]
    code, js, err = env.plan_digest(["--pair", f"{A}={R}", *now_arg])
    p = js["plans"][0] if js else {}
    check("B plan: the import stops before the live hour (the live row exists only as a 5 minute row) and a bridge is needed", code == 0 and p["bridge"].get("needed") and p["range"]["last"] == cur_hour - H, f"{code} {err} {p.get('range')} {p.get('reasons')}")
    code, js2, err = env.plan_digest(["--pair", f"{A}={RAWS[1]}", *now_arg])
    check("B the live alias says which counter it reads: a pair that names another counter is refused (MAPPING_MISMATCH)", code == 1 and any(r["code"] == "MAPPING_MISMATCH" for r in js2["plans"][0]["reasons"]), str(js2 and js2["plans"][0]["reasons"]))
    code, out, err = env.apply(["--pair", f"{A}={R}", *now_arg], bk)
    check("B apply exits 0", code == 0, err)
    run_dir = os.path.join(bk, sorted(os.listdir(bk))[0])
    # the bridge can already be PLANNED from the 5 minute row (no hourly row of the live hour yet): keep its delta to compare with the one from the hourly row
    code, out, err = env.tool(["bridge", "--run-dir", run_dir, "--now", ha_now(inst), "--json"])
    b5 = json.loads(out)["plans"][0] if out.strip().startswith("{") else {}
    check("B before the live hour's hourly row exists the bridge is planned from the 5 minute row", code == 0 and b5.get("status") == "OK" and b5.get("kind") == "5minute", out[:300])
    # the measured discontinuity: wait for the hourly row of the live hour (compiled at the top of the next hour)
    print("      waiting for the hourly row of the live hour (top of the next hour, shifted clock) ...")
    deadline = time.time() + 900
    live_hourly = []
    while time.time() < deadline:
        feed()
        live_hourly = ha.rows(A, cur_hour, cur_hour + H, "hour", ("state", "sum"))
        if live_hourly:
            break
        time.sleep(20.0)
    check("B the alias has its first hourly row", bool(live_hourly))
    imp_last = ha.rows(A, cur_hour - H, cur_hour, "hour", ("state", "sum"))[0]
    chg = ha.rows(A, cur_hour - H, cur_hour + H, "hour", ("change",))
    print(f"      imported last row: sum {imp_last['sum']:.3f} state {imp_last['state']:.3f}; first live hourly row: sum {live_hourly[0]['sum']:.3f} state {live_hourly[0]['state']:.3f}")
    print("      hourly changes around the join (BEFORE the bridge):", [(M.iso_utc(r["start"])[11:16], round(r["change"], 3)) for r in chg])
    check("B WITHOUT the bridge the first live hour's change is hugely negative (the join is a fall; MEASURED)", chg[-1]["change"] < -100, str(chg))
    # bridge
    now_arg = ["--now", ha_now(inst)]
    code, out, err = env.tool(["bridge", "--run-dir", run_dir, *now_arg, "--json"])
    bj = json.loads(out)
    check("B bridge dry run: OK, delta computed, nothing written", code == 0 and bj["plans"][0]["status"] == "OK" and ha.rows(A, cur_hour, cur_hour + H, "hour", ("sum",))[0]["sum"] == live_hourly[0]["sum"], out[:300])
    check("B the lift planned from the hourly row equals the one planned from the 5 minute row (both rows lie on one chain)", b5.get("delta") is not None and abs(bj["plans"][0]["delta"] - b5["delta"]) < 1e-6 and bj["plans"][0]["kind"] == "hour", f"{b5.get('delta')} {bj['plans'][0].get('delta')}")
    code, out, err = env.tool(["bridge", "--run-dir", run_dir, *now_arg, "--yes-write", "--confirm-digest", bj["digest"], "--json"])
    check("B bridge applied", code == 0 and A in json.loads(out)["applied"], err + out[:200])
    chg2 = ha.rows(A, cur_hour - H, cur_hour + H, "hour", ("change", "state"))
    counter_diff = live_hourly[0]["state"] - imp_last["state"]
    print("      hourly changes around the join (AFTER the bridge):", [(M.iso_utc(r["start"])[11:16], round(r["change"], 3)) for r in chg2], "counter difference", round(counter_diff, 3))
    check("B after the bridge the live hour's change equals the counter difference since the last imported hour", abs(chg2[-1]["change"] - counter_diff) < 1e-6, str(chg2))
    check("B the imported hours before the join are unchanged by the bridge", abs(ha.rows(A, cur_hour - H, cur_hour, "hour", ("sum",))[0]["sum"] - imp_last["sum"]) < 1e-9)
    code, out, err = env.tool(["bridge", "--run-dir", run_dir, "--now", ha_now(inst), "--json"])
    check("B a second bridge is a no-op (idempotent)", json.loads(out)["plans"][0]["status"] == "NOOP", out[:200])
    vs = t.call({"type": "recorder/validate_statistics"})
    print("      recorder/validate_statistics for the alias after the import and the bridge:", vs.get(A))
    check("B Home Assistant's own statistics validation reports no issue for the alias after the import and the bridge", not vs.get(A), str(vs.get(A)))
    # does the recorder continue from the lifted short-term row? wait for two more 5 minute rows
    last5 = ha.rows(A, cur_hour, None, "5minute", ("state", "sum"))[-1]
    deadline = time.time() + 780
    more = []
    while time.time() < deadline:
        feed()
        rows5 = ha.rows(A, cur_hour, None, "5minute", ("state", "sum"))
        more = [r for r in rows5 if r["start"] > last5["start"]]
        if len(more) >= 2:
            break
        time.sleep(20.0)
    check("B two more 5 minute rows were compiled after the bridge", len(more) >= 2)
    ok = True
    prev = last5
    for r in more[:2]:
        ok = ok and abs((r["sum"] - prev["sum"]) - (r["state"] - prev["state"])) < 0.06 and r["sum"] >= prev["sum"] - 1e-9
        prev = r
    check("B the recorder continued the sum from the lifted row: the new rows' sum steps equal their counter steps (to the alias's 0.1 rounding), none falls", ok, str([(M.iso_utc(x['start'])[11:16], x['state'], x['sum']) for x in [last5] + more[:2]]))
    check("B the lifted sums are far above zero (the chain was not restarted)", more[0]["sum"] > 100)
    # restart in the middle: graceful stop, start again; the sensors come back; one more row must continue
    t.close()
    print("      restarting Home Assistant ...")
    ha_now_s = ha_now(inst)
    inst.stop()
    inst.clock = ha_now_s                                     # restart on the same shifted clock (a short outage, not a jump of hours)
    inst.start()
    inst.wait_running()
    t = env.ws()
    ha = M.Ha(t, allow_write=True)
    check("B after the restart the lifted rows are still there", ha.rows(A, cur_hour, None, "5minute", ("sum",))[-1]["sum"] > 100)
    # rollback: the bridge is undone (all rows from the live hour on), the imported hours are cleared
    code, out, err = env.tool(["rollback", "--run-dir", run_dir, "--yes-write", "--json"])
    rj = json.loads(out) if out.strip().startswith("{") else {}
    check("B rollback exits 0", code == 0, err)
    rows_after = ha.rows(A, 0, None, "hour", ("state", "sum"))
    live_after = [r for r in rows_after if r["start"] >= cur_hour]
    check("B rollback: no imported hour is left, the live hours remain", all(r["start"] >= cur_hour for r in rows_after) and len(live_after) >= 1, f"{len(rows_after)} {len(live_after)}")
    check("B rollback: the live row's sum is back to the live value (bridge undone)", abs(live_after[0]["sum"] - live_hourly[0]["sum"]) < 1e-6, f"{live_after[0]['sum']} vs {live_hourly[0]['sum']}")
    check("B rollback: the metadata stays (live rows remain)", A in ha.metadata([A]))
    t.close()


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", required=True)
    ap.add_argument("--port", type=int, default=18133)
    ap.add_argument("--scenario", choices=["history", "live", "year"], required=True)
    ap.add_argument("--chart-queries")
    ap.add_argument("--clock", default="2026-12-14T10:50:00+00:00")
    ap.add_argument("--backup-root", required=True)
    ap.add_argument("--out")
    a = ap.parse_args()
    os.makedirs(a.backup_root, exist_ok=True)
    inst = L.Instance(a.config, a.port, clock=a.clock if a.scenario == "live" else None)
    env = Env(inst)
    qp = json.load(open(a.chart_queries, encoding="ascii")) if a.chart_queries else None
    rc = 0
    try:
        inst.start()
        inst.onboard()
        inst.wait_running()
        if a.scenario == "history":
            scenario_history(env, qp, a.backup_root)
        elif a.scenario == "year":
            scenario_year(env, qp, a.backup_root)
        else:
            scenario_live(env, a.backup_root, a.clock)
    except Exception:                                      # noqa: BLE001
        traceback.print_exc()
        check("the suite ran to the end without an exception", False, "see the traceback")
    finally:
        inst.stop()
        print("instance stopped:", inst.proc is None)
    fails = [r for r in RES if not r[1]]
    print(f"\n{len(RES) - len(fails)} passed, {len(fails)} failed")
    if a.out:
        with open(a.out, "w", encoding="ascii") as fh:
            json.dump([{"check": n, "pass": p, "detail": d} for n, p, d in RES], fh, indent=1)
    return 1 if fails else rc


if __name__ == "__main__":
    sys.exit(main())
