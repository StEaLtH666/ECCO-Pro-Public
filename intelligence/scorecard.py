"""Prediction scorecard: persist every forecast, score it when its horizon has passed, learn from the error.

SQLite (stdlib) in a file of its own - never in the Home Assistant recorder
database. Everything takes explicit timestamps; nothing reads the clock.

A forecast row carries what was predicted (p50 and a p10-p90 band), when and for
what horizon, which model/config/feature snapshot produced it and why
(explanation). Later `resolve()` fills in the actual, the signed error
(actual - predicted: positive = under-forecast), absolute and percentage error
and whether the actual fell inside the band. `metrics()` and `insights()` turn
those rows into MAE / RMSE / bias / interval coverage and plain-language
findings such as "I have been underestimating Wednesday mornings by 1.2 kWh".

SOC forecasts are conditional on the plan being followed. They are only scored
when the planned charge target was approximately reached; otherwise the row is
VOID_SCENARIO, so a controller decision cannot masquerade as a model error."""

from __future__ import annotations

import hashlib
import json
import sqlite3
from datetime import date, datetime, timedelta, timezone
from typing import Iterable

from . import solar_record as solar_notebook  # noqa: F401  the solar notebook (D2, D13) is a second file beside this database, written by the runtime store; it is named here so the kit's vendor closure (built from this module) carries it
from . import stats
from .config import SiteConfig
from .history import History
from .timeutil import UTC, day_bounds, ts, zone

SCHEMA_VERSION = 1
SETTLE_HOURS = 2.0              # wait this long after a horizon ends before scoring (statistics lag)
BAND_NOMINAL = 0.8

DDL = """
CREATE TABLE IF NOT EXISTS schema_meta (key TEXT PRIMARY KEY, value TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS model_runs (
    run_id        INTEGER PRIMARY KEY AUTOINCREMENT,
    issued_utc    TEXT NOT NULL,
    model_version TEXT NOT NULL,
    config_hash   TEXT NOT NULL,
    feature_hash  TEXT NOT NULL,
    features_json TEXT NOT NULL,
    status        TEXT NOT NULL,
    confidence    REAL,
    mode          TEXT NOT NULL DEFAULT 'SHADOW',
    UNIQUE (issued_utc, model_version, feature_hash)
);
CREATE TABLE IF NOT EXISTS forecasts (
    forecast_id        INTEGER PRIMARY KEY AUTOINCREMENT,
    run_id             INTEGER NOT NULL REFERENCES model_runs(run_id),
    kind               TEXT NOT NULL,
    unit               TEXT NOT NULL,
    issued_utc         TEXT NOT NULL,
    horizon_start_utc  TEXT NOT NULL,
    horizon_end_utc    TEXT NOT NULL,
    horizon_minutes    INTEGER NOT NULL,
    lead_minutes       INTEGER NOT NULL,
    target_weekday     INTEGER NOT NULL,
    target_hour        INTEGER NOT NULL,
    predicted          REAL NOT NULL,
    band_low           REAL,
    band_high          REAL,
    band_nominal       REAL NOT NULL DEFAULT 0.8,
    confidence         REAL,
    model_version      TEXT NOT NULL,
    feature_hash       TEXT NOT NULL,
    explanation_json   TEXT,
    status             TEXT NOT NULL DEFAULT 'PENDING',
    actual             REAL,
    error              REAL,
    abs_error          REAL,
    pct_error          REAL,
    in_band            INTEGER,
    scored_utc         TEXT,
    score_note         TEXT,
    UNIQUE (run_id, kind, horizon_start_utc, horizon_end_utc)
);
CREATE INDEX IF NOT EXISTS ix_forecasts_status ON forecasts (status, horizon_end_utc);
CREATE INDEX IF NOT EXISTS ix_forecasts_kind ON forecasts (kind, target_weekday, target_hour);
CREATE TABLE IF NOT EXISTS recommendations (
    rec_id        INTEGER PRIMARY KEY AUTOINCREMENT,
    run_id        INTEGER NOT NULL REFERENCES model_runs(run_id),
    kind          TEXT NOT NULL,
    value         REAL,
    unit          TEXT,
    confidence    REAL,
    reasons_json  TEXT NOT NULL,
    valid_until_utc TEXT,
    mode          TEXT NOT NULL DEFAULT 'SHADOW',
    outcome_json  TEXT,
    UNIQUE (run_id, kind)
);
"""

# Durable advice log (additive: a table of its own; no existing table or query is touched). The table is NOT created when the
# scorecard is opened: record_advice creates it on the first advice write, inside its own try, so a pre-existing table of another
# shape, a failing CREATE or a full disk can only fail the advice write (counted), never the scorecard's own paths or the store gate.
# What is written: for each of the two kinds, one row per slot cycle (the integration's slot cycles run 26 times a day, so at most
# about 52 rows a day, about 21 000 rows over the 400-day retention, a few MB). An identical re-publish is skipped only while the
# latest row of its kind is still current (its validity end, for the dump its window); the engine's validity is at most 900 s and
# slots are an hour apart, so in practice every slot cycle writes its two rows. Nothing else is written here (the incident table
# below is written only by persist_advice_incidents, after a verified advice write).
ADVICE_LOG_DDL = """
CREATE TABLE IF NOT EXISTS advice_log (
    advice_id        INTEGER PRIMARY KEY AUTOINCREMENT,
    kind             TEXT NOT NULL,
    status           TEXT NOT NULL,
    issued_utc       TEXT NOT NULL,
    valid_until_utc  TEXT,
    window_start_utc TEXT,
    window_end_utc   TEXT,
    target_soc_pct   REAL,
    effective_reserve_pct REAL,
    conservative_fallback INTEGER NOT NULL DEFAULT 0,
    stop_soc_pct     REAL,
    export_kwh       REAL,
    export_kw_avg    REAL,
    dump_advisable   INTEGER,
    duration_min     REAL,
    confidence       TEXT,
    reasons_json     TEXT NOT NULL,
    run_id           INTEGER,
    content_hash     TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS ix_advice_log_kind_issued ON advice_log (kind, issued_utc);
"""
ADVICE_LOG_KINDS = ("charge_target", "dump_to_grid")
ADVICE_LOG_RETENTION_DAYS = 400
ADVICE_LOG_COLUMNS = ("advice_id", "kind", "status", "issued_utc", "valid_until_utc", "window_start_utc", "window_end_utc",
                      "target_soc_pct", "effective_reserve_pct", "conservative_fallback", "stop_soc_pct", "export_kwh",
                      "export_kw_avg", "dump_advisable", "duration_min", "confidence", "reasons_json", "run_id", "content_hash")
ADVICE_LOG_MISSING, ADVICE_LOG_INCOMPATIBLE, ADVICE_LOG_OK = "MISSING", "INCOMPATIBLE", "OK"

# The advice log's INCIDENTS (additive; a table of its own, never touching the scorecard's tables or advice_log). A failed advice write
# opens an incident in the runtime's memory (runtime/store.py, AdviceHealth); once the database has taken a LATER advice write and that
# write has been read back (a verified write), the CLOSED incident is written here so that it survives a restart for diagnosis.
# The table is created only at that moment: not when the scorecard is opened, not by an advice write, and never while the database
# cannot take the advice write (only closed incidents are written, and only after a verified write). It keeps the newest
# ADVICE_INCIDENTS_KEPT incidents (by their first failure) and holds counts, times and an exception CLASS NAME, never a message.
ADVICE_INCIDENT_DDL = """
CREATE TABLE IF NOT EXISTS advice_incident (
    first_failed_utc TEXT PRIMARY KEY,
    last_failed_utc  TEXT NOT NULL,
    failed_count     INTEGER NOT NULL,
    missed_slots     INTEGER NOT NULL,
    reason           TEXT NOT NULL,
    first_reason     TEXT NOT NULL,
    first_issued_utc TEXT,
    last_issued_utc  TEXT,
    recovered_utc    TEXT NOT NULL,
    rows_since       INTEGER NOT NULL,
    recorded_utc     TEXT NOT NULL
);
"""
ADVICE_INCIDENT_COLUMNS = ("first_failed_utc", "last_failed_utc", "failed_count", "missed_slots", "reason", "first_reason",
                           "first_issued_utc", "last_issued_utc", "recovered_utc", "rows_since", "recorded_utc")
ADVICE_INCIDENTS_KEPT = 10                     # the newest incidents kept, in the runtime's memory and in the table
ADVICE_READ_BACK_MISSING = "AdviceReadBackMissing"   # the reason of a write whose rows were not found again (a code, not an exception)
UNKNOWN_ERROR = "UnknownError"
MAX_REASON_CHARS = 40


def incident_reason(value: object) -> str:
    """The only thing an incident keeps of an error: an exception CLASS NAME (an ASCII identifier of at most MAX_REASON_CHARS
    characters). Anything else (a message, a path, a value, an empty or non-text value) becomes UnknownError."""
    if isinstance(value, str) and 0 < len(value) <= MAX_REASON_CHARS and value.isascii() and value.isidentifier():
        return value
    return UNKNOWN_ERROR


def _table_status(db: sqlite3.Connection, table: str, columns: tuple) -> str:
    cols = {r[1] for r in db.execute(f"PRAGMA table_info({table})")}
    if not cols:
        return ADVICE_LOG_MISSING
    return ADVICE_LOG_OK if set(columns) <= cols else ADVICE_LOG_INCOMPATIBLE


def advice_log_status(db: sqlite3.Connection) -> str:
    """READ-ONLY (a PRAGMA; safe on a mode=ro connection): MISSING (no advice_log table), INCOMPATIBLE (a table of that name that
    lacks a column this module reads and writes) or OK."""
    return _table_status(db, "advice_log", ADVICE_LOG_COLUMNS)


def advice_incident_status(db: sqlite3.Connection) -> str:
    """The same for the advice_incident table (read-only; MISSING until an incident has been persisted)."""
    return _table_status(db, "advice_incident", ADVICE_INCIDENT_COLUMNS)


def _num(v):
    return float(v) if isinstance(v, (int, float)) and not isinstance(v, bool) and v == v and abs(v) != float("inf") else None


def advice_log_rows(published: dict, *, dump_duration_min: float | None = None, run_id: int | None = None) -> list[dict]:
    """Pure: the advice_log rows for one cycle, from the published payloads ({entity_id: (state, recorded, unrecorded)}, the
    output of advisory_contract.to_entity_payloads). Only what was actually published is read, so a withheld or non-numeric
    item is logged with its status and no numbers. `dump_duration_min` is the intended Dump-to-Grid duration (a DumpInputs
    input, not part of the recommendation)."""
    rows = []
    for _eid, (_state, rec, unrec) in published.items():
        kind = rec.get("kind")
        if kind not in ADVICE_LOG_KINDS or rec.get("status") not in ("OK", "BLOCKED", "INSUFFICIENT_DATA"):
            continue
        adv = (unrec or {}).get("advice") or {}
        ok = rec["status"] == "OK" and "blocker_codes" not in adv
        r = {"kind": kind, "status": rec["status"], "issued_utc": rec["generated_at"], "valid_until_utc": rec.get("valid_until"),
             "window_start_utc": None, "window_end_utc": None, "target_soc_pct": None, "effective_reserve_pct": None,
             "conservative_fallback": 0, "stop_soc_pct": None, "export_kwh": None, "export_kw_avg": None,
             "dump_advisable": None, "duration_min": None, "confidence": rec.get("confidence"),
             "reasons_json": json.dumps(list(rec.get("reason_codes") or []), sort_keys=True), "run_id": run_id}
        if ok:
            r["effective_reserve_pct"] = _num(adv.get("effective_reserve_pct"))
            if kind == "charge_target":
                w = adv.get("window")
                if isinstance(w, (list, tuple)) and len(w) == 2:
                    r["window_start_utc"], r["window_end_utc"] = _iso(datetime.fromisoformat(w[0])), _iso(datetime.fromisoformat(w[1]))
                r["target_soc_pct"] = _num(adv.get("target_soc_pct"))
                r["conservative_fallback"] = 1 if adv.get("conservative_fallback") else 0
            else:
                gen = datetime.fromisoformat(rec["generated_at"])
                dur = _num(dump_duration_min)
                r["stop_soc_pct"] = r["target_soc_pct"] = _num(adv.get("stop_soc_pct"))
                r["export_kwh"], r["export_kw_avg"] = _num(adv.get("export_kwh")), _num(adv.get("export_kw_avg"))
                r["dump_advisable"] = None if adv.get("dump_advisable") is None else int(bool(adv.get("dump_advisable")))
                if dur is not None and dur > 0:
                    r["duration_min"] = dur
                    r["window_start_utc"], r["window_end_utc"] = _iso(gen), _iso(gen + timedelta(minutes=dur))
        r["issued_utc"] = _iso(datetime.fromisoformat(r["issued_utc"]))
        if r["valid_until_utc"]:
            r["valid_until_utc"] = _iso(datetime.fromisoformat(r["valid_until_utc"]))
        rows.append(r)
    return rows


def _advice_hash(r: dict) -> str:
    """Content hash: everything except the issue time, run id, validity end (it rolls forward each cycle) and the dump window (issue time + duration), so an identical re-publish hashes the same."""
    body = {k: v for k, v in r.items() if k not in ("issued_utc", "run_id", "valid_until_utc")}
    if r["kind"] == "dump_to_grid":        # its window is issue time + duration: moves every cycle, not a change
        body.pop("window_start_utc"); body.pop("window_end_utc")
    return hashlib.sha256(json.dumps(body, sort_keys=True).encode()).hexdigest()[:24]


def _utc_text(value: object) -> str:
    """An aware ISO time as UTC ISO text (a naive or malformed one raises: it is not stored)."""
    d = datetime.fromisoformat(str(value))
    if d.tzinfo is None:
        raise ValueError("an incident time carries a UTC offset")
    return _iso(d)


def _incident_row(inc: dict, now: datetime) -> tuple:
    """The advice_incident row (ADVICE_INCIDENT_COLUMNS order) of one closed incident; reasons only as class names."""
    return (_utc_text(inc["first_failed_utc"]), _utc_text(inc["last_failed_utc"]), int(inc["failed_count"]), int(inc["missed_slots"]),
            incident_reason(inc.get("reason")), incident_reason(inc.get("first_reason")),
            _utc_text(inc["first_issued_utc"]) if inc.get("first_issued_utc") else None,
            _utc_text(inc["last_issued_utc"]) if inc.get("last_issued_utc") else None,
            _utc_text(inc["recovered_utc"]), int(inc["rows_since"]), _iso(now))


# Two-sided Student-t critical values at p = 0.001, i.e. a Bonferroni-style allowance for the ~50 weekday x
# window-kind comparisons that insights() scans (0.05 / 50). Plain "3 sigma" is not enough with n of 6-10.
_T_CRIT_P001 = {2: 31.6, 3: 12.9, 4: 8.61, 5: 6.87, 6: 5.96, 7: 5.41, 8: 5.04, 9: 4.78, 10: 4.59, 12: 4.32, 15: 4.07,
                20: 3.85, 30: 3.65, 60: 3.46}


def t_crit(df: int) -> float:
    for k in sorted(_T_CRIT_P001):
        if df <= k:
            return _T_CRIT_P001[k]
    return 3.3


def _iso(dt: datetime) -> str:
    return dt.astimezone(UTC).isoformat()


class Scorecard:
    def __init__(self, path: str = ":memory:", tz_name: str = "Europe/London"):
        self.db = sqlite3.connect(path)
        self.db.row_factory = sqlite3.Row
        self.tz = zone(tz_name)
        self.db.executescript(DDL)
        self.advice_write_failures = 0                 # the advice log's own failures (record_advice); nothing else counts here
        self.advice_last_error: str | None = None      # the exception class name of the last such failure (never a message)
        self.advice_unverified_writes = 0              # writes that raised nothing but whose rows were not read back (see record_advice)
        self.advice_last_verified: bool | None = None  # last record_advice: True verified, False failed or unverified, None no write
        self.advice_last_ids: list[int] = []           # the advice_id of each row the last record_advice inserted and committed
        self.incident_write_failures = 0               # the incident table's own failures (persist_advice_incidents)
        self.incident_last_error: str | None = None    # their exception class name (never a message)
        self.db.execute("INSERT OR IGNORE INTO schema_meta VALUES ('schema_version', ?)", (str(SCHEMA_VERSION),))
        self.db.commit()

    # --- write ----------------------------------------------------------------------------------------------
    def record_run(self, report: dict) -> int:
        issued = datetime.fromisoformat(report["generated_for"])
        feats = json.dumps(report["features"], sort_keys=True, default=str)
        cur = self.db.execute(
            "INSERT OR IGNORE INTO model_runs (issued_utc, model_version, config_hash, feature_hash, features_json, status, confidence, mode) "
            "VALUES (?,?,?,?,?,?,?,?)",
            (_iso(issued), report["model_version"], report["config_hash"], report["feature_hash"], feats, report["status"],
             report["confidence"]["overall"], report["mode"]))
        if cur.rowcount == 0:                       # identical run already recorded: idempotent
            row = self.db.execute("SELECT run_id FROM model_runs WHERE issued_utc=? AND model_version=? AND feature_hash=?",
                                  (_iso(issued), report["model_version"], report["feature_hash"])).fetchone()
            return int(row["run_id"])
        run_id = int(cur.lastrowid)
        for r in report["forecast_records"]:
            t0 = datetime.fromisoformat(r["horizon_start"])
            t1 = datetime.fromisoformat(r["horizon_end"])
            loc = t0.astimezone(self.tz)       # weekday/hour of the horizon START: a 'Wednesday day' starts on Wednesday
            self.db.execute(
                "INSERT OR IGNORE INTO forecasts (run_id, kind, unit, issued_utc, horizon_start_utc, horizon_end_utc, horizon_minutes, "
                "lead_minutes, target_weekday, target_hour, predicted, band_low, band_high, band_nominal, confidence, model_version, "
                "feature_hash, explanation_json) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                (run_id, r["kind"], r["unit"], _iso(issued), _iso(t0), _iso(t1), int((t1 - t0).total_seconds() // 60),
                 int((t0 - issued).total_seconds() // 60), loc.weekday(), loc.hour, r["p50"], r["p10"], r["p90"], BAND_NOMINAL,
                 r["confidence"], report["model_version"], report["feature_hash"], json.dumps(r.get("explanation"), default=str)))
        rec = report.get("recommended") or {}
        ot = rec.get("overnight_target")
        if ot:
            self.db.execute(
                "INSERT OR IGNORE INTO recommendations (run_id, kind, value, unit, confidence, reasons_json, valid_until_utc, mode) "
                "VALUES (?,?,?,?,?,?,?,?)",
                (run_id, "overnight_target_soc", ot["recommended_target_soc_pct"], "%", report["confidence"]["overall"],
                 json.dumps([r["text"] for r in rec.get("reasons", [])]), ot["window"][1], report["mode"]))
        se = rec.get("safe_export")
        if se is not None:
            self.db.execute(
                "INSERT OR IGNORE INTO recommendations (run_id, kind, value, unit, confidence, reasons_json, valid_until_utc, mode) "
                "VALUES (?,?,?,?,?,?,?,?)",
                (run_id, "safe_export_kwh", se.get("kwh", 0.0), "kWh", report["confidence"]["overall"],
                 json.dumps([r["text"] for r in rec.get("reasons", []) if r["code"].startswith("EXPORT")]),
                 _iso(issued + timedelta(minutes=30)), report["mode"]))
        self.db.commit()
        return run_id

    def advice_log_status(self) -> str:
        """MISSING, INCOMPATIBLE or OK (module function advice_log_status on this connection). Writes nothing."""
        return advice_log_status(self.db)

    def _ensure_advice_log(self) -> None:
        """Make the advice_log table exist, for the advice WRITE path only (record_advice calls it inside its own try; opening the
        scorecard never does): MISSING -> run the DDL; INCOMPATIBLE (a table of that name with other columns) -> raise
        sqlite3.DatabaseError without touching it; OK -> nothing to do."""
        st = advice_log_status(self.db)
        if st == ADVICE_LOG_INCOMPATIBLE:
            raise sqlite3.DatabaseError("advice_log exists with another shape")
        if st == ADVICE_LOG_MISSING:
            self.db.executescript(ADVICE_LOG_DDL)

    def record_advice(self, published: dict, *, dump_duration_min: float | None = None, run_id: int | None = None) -> int:
        """Durably log the advice just published (see advice_log_rows). Never raises and never changes the caller's outputs:
        any failure (the table cannot be created or is of another shape, the write fails) is rolled back, counted in
        `advice_write_failures` (its exception class in `advice_last_error`) and 0 is returned; it cannot affect the scorecard's
        own paths, because the table is created HERE, on the first write, and not when the scorecard is opened. Returns the rows
        written. A row identical in content to the latest one of its kind is skipped only while that row is still current (the
        dump: its window; the rest: its validity end), so with the engine's validity of at most 900 s and hourly slot cycles every
        cycle normally writes its rows (one per kind). Rows older than ADVICE_LOG_RETENTION_DAYS are dropped at write time.

        VERIFIED WRITE. After the commit the rows just inserted are read back by their own advice_id (an indexed read; kind, issue
        time and content hash must match) and `advice_last_verified` says what happened: True (every row found), False (the write
        failed, or it returned without an error but a row was not found again, or the read-back itself failed: the last two are
        counted in `advice_unverified_writes`, with the code AdviceReadBackMissing or the read-back's exception class name as
        `advice_last_error`) or None (nothing was written: no advice, or an identical re-publish while current). The ids are kept in
        `advice_last_ids`. The read-back is part of this call's own isolation: it never raises."""
        self.advice_last_verified, self.advice_last_ids = None, []
        ids: list[int] = []
        expect: list[tuple] = []
        try:
            self._ensure_advice_log()
            for r in advice_log_rows(published, dump_duration_min=dump_duration_min, run_id=run_id):
                h = _advice_hash(r)
                last = self.db.execute("SELECT content_hash, valid_until_utc, window_end_utc FROM advice_log WHERE kind=? "
                                       "ORDER BY issued_utc DESC, advice_id DESC LIMIT 1", (r["kind"],)).fetchone()
                if last is not None and last["content_hash"] == h:
                    # a duplicate only while the latest row is still current (dump: its window; others: its validity)
                    lim = last["valid_until_utc"]
                    if r["kind"] == "dump_to_grid" and last["window_end_utc"] is not None:
                        lim = last["window_end_utc"]       # no duration known: fall back to the validity end
                    if lim is not None and lim > r["issued_utc"]:
                        continue
                cols = list(r) + ["content_hash"]
                cur = self.db.execute(f"INSERT INTO advice_log ({','.join(cols)}) VALUES ({','.join('?' * len(cols))})",
                                      [r[c] for c in r] + [h])
                ids.append(int(cur.lastrowid))
                expect.append((r["kind"], r["issued_utc"], h))
                cutoff = _iso(datetime.fromisoformat(r["issued_utc"]) - timedelta(days=ADVICE_LOG_RETENTION_DAYS))
                self.db.execute("DELETE FROM advice_log WHERE issued_utc < ?", (cutoff,))
            self.db.commit()
        except Exception as exc:  # noqa: BLE001 - isolated on purpose: counted, only the class name kept
            self.advice_write_failures += 1
            self.advice_last_error = type(exc).__name__
            self.advice_last_verified = False
            try:
                self.db.rollback()
            except Exception:
                pass
            return 0
        if not ids:
            return 0                                       # nothing to write (no advice, or a re-publish while current): neutral
        self.advice_last_ids = ids
        self.advice_last_verified = self._verify_advice(ids, expect)
        return len(ids)

    def _read_back_advice(self, ids: list[int]) -> dict[int, tuple]:
        """{advice_id: (kind, issued_utc, content_hash)} of the rows that exist, each read by its own id (the primary key)."""
        found: dict[int, tuple] = {}
        for advice_id in ids:
            row = self.db.execute("SELECT kind, issued_utc, content_hash FROM advice_log WHERE advice_id=?", (advice_id,)).fetchone()
            if row is not None:
                found[advice_id] = (row["kind"], row["issued_utc"], row["content_hash"])
        return found

    def _verify_advice(self, ids: list[int], expect: list[tuple]) -> bool:
        """True when every row just committed is read back as written. Never raises: a read-back that fails, or a row that is not
        found, is an UNVERIFIED write (counted, only a class name or a code kept) and gives False."""
        try:
            found = self._read_back_advice(ids)
            verified = all(found.get(i) == e for i, e in zip(ids, expect))
        except Exception as exc:  # noqa: BLE001 - the read-back is isolated like the write; only the class name is kept
            self.advice_unverified_writes += 1
            self.advice_last_error = type(exc).__name__
            return False
        if not verified:
            self.advice_unverified_writes += 1
            self.advice_last_error = ADVICE_READ_BACK_MISSING
        return verified

    def advice_incident_status(self) -> str:
        """MISSING, INCOMPATIBLE or OK for the advice_incident table (module function advice_incident_status). Writes nothing."""
        return advice_incident_status(self.db)

    def _ensure_incident_table(self) -> None:
        """Make the advice_incident table exist, for persist_advice_incidents only: MISSING -> run the DDL; INCOMPATIBLE -> raise
        sqlite3.DatabaseError without touching the table; OK -> nothing to do. Opening the scorecard never calls it."""
        st = advice_incident_status(self.db)
        if st == ADVICE_LOG_INCOMPATIBLE:
            raise sqlite3.DatabaseError("advice_incident exists with another shape")
        if st == ADVICE_LOG_MISSING:
            self.db.executescript(ADVICE_INCIDENT_DDL)

    def persist_advice_incidents(self, incidents, now: datetime) -> dict:
        """Write the CLOSED incidents of `incidents` (dicts with the first ten fields of ADVICE_INCIDENT_COLUMNS; an incident without
        `recovered_utc` is still open and is neither written nor reported) in the advice_incident table, which is created by the
        first such write, and keep only the newest ADVICE_INCIDENTS_KEPT rows. An incident is identified by its first failure, so
        writing it again replaces it. The caller calls this only after a verified advice write (the database has just proved
        that it takes writes). Never raises: a failure (a table of another shape, a failing CREATE, a malformed incident, a full
        disk) is rolled back, counted in `incident_write_failures` and returned as {"persisted": [], "error": <class name>}.
        Returns {"persisted": [first_failed_utc, ...], "error": None or a class name}. A reason is stored only when it is an
        exception class name (incident_reason), otherwise as UnknownError; `now` is the time it is recorded."""
        out: dict = {"persisted": [], "error": None}
        try:
            rows = []
            for inc in incidents:
                if not isinstance(inc, dict) or not inc.get("recovered_utc"):
                    continue
                rows.append(_incident_row(inc, now))
            if not rows:
                return out
            self._ensure_incident_table()
            for row in rows:
                self.db.execute(f"INSERT OR REPLACE INTO advice_incident ({','.join(ADVICE_INCIDENT_COLUMNS)}) "
                                f"VALUES ({','.join('?' * len(ADVICE_INCIDENT_COLUMNS))})", row)
            self.db.execute("DELETE FROM advice_incident WHERE first_failed_utc NOT IN "
                            "(SELECT first_failed_utc FROM advice_incident ORDER BY first_failed_utc DESC LIMIT ?)",
                            (ADVICE_INCIDENTS_KEPT,))
            self.db.commit()
            out["persisted"] = [row[0] for row in rows]
            return out
        except Exception as exc:  # noqa: BLE001 - isolated on purpose: counted, only the class name kept
            self.incident_write_failures += 1
            self.incident_last_error = type(exc).__name__
            out["persisted"], out["error"] = [], type(exc).__name__
            try:
                self.db.rollback()
            except Exception:
                pass
            return out

    def advice_incidents(self) -> list[dict]:
        """Read-only: the stored incidents, newest first (by their first failure), as dicts of ADVICE_INCIDENT_COLUMNS. A missing
        or incompatible table gives no rows (advice_incident_status() says which); it never raises for that."""
        if advice_incident_status(self.db) != ADVICE_LOG_OK:
            return []
        got = self.db.execute(f"SELECT {','.join(ADVICE_INCIDENT_COLUMNS)} FROM advice_incident ORDER BY first_failed_utc DESC").fetchall()
        return [dict(zip(ADVICE_INCIDENT_COLUMNS, tuple(r))) for r in got]

    def advice_records(self, start: datetime | None = None, end: datetime | None = None, kind: str | None = None) -> list[dict]:
        """Read-only: the logged advice issued in [start, end) (UTC instants; both optional), oldest first, as the dicts of the
        Ghost's AdviceRecord.from_dict (the same mapping as tools/advice_export.py). Writes nothing. A missing or incompatible
        advice_log table gives no rows (advice_log_status() says which); it never raises for that."""
        if advice_log_status(self.db) != ADVICE_LOG_OK:
            return []
        q, args = "SELECT * FROM advice_log WHERE 1=1", []
        if start is not None:
            q, args = q + " AND issued_utc >= ?", args + [_iso(start)]
        if end is not None:
            q, args = q + " AND issued_utc < ?", args + [_iso(end)]
        if kind is not None:
            q, args = q + " AND kind = ?", args + [kind]
        out = []
        for r in self.db.execute(q + " ORDER BY issued_utc, advice_id", args):
            out.append({"kind": r["kind"], "status": r["status"], "issued_at": r["issued_utc"],
                        "window_start": r["window_start_utc"], "window_end": r["window_end_utc"],
                        "target_soc_pct": r["target_soc_pct"], "export_kwh": r["export_kwh"], "export_kw": r["export_kw_avg"],
                        "effective_reserve_pct": r["effective_reserve_pct"],
                        "conservative_fallback": bool(r["conservative_fallback"]),
                        "dump_advisable": True if r["dump_advisable"] is None else bool(r["dump_advisable"]),
                        "advice_id": f"advice_log:{r['advice_id']}"})
        return out

    # --- score ----------------------------------------------------------------------------------------------
    def resolve(self, history: History, cfg: SiteConfig, now: datetime) -> list[dict]:
        """Score every PENDING forecast whose horizon ended at least SETTLE_HOURS ago."""
        cutoff = _iso(now - timedelta(hours=SETTLE_HOURS))
        rows = self.db.execute("SELECT * FROM forecasts WHERE status='PENDING' AND horizon_end_utc <= ? ORDER BY forecast_id",
                               (cutoff,)).fetchall()
        done = []
        for r in rows:
            t0 = datetime.fromisoformat(r["horizon_start_utc"])
            t1 = datetime.fromisoformat(r["horizon_end_utc"])
            kind = r["kind"]
            actual, status, note = None, "VOID_NO_DATA", "no usable history for the horizon"
            if kind.startswith("load_kwh:"):
                actual = history.energy_scaled("load", t0, t1, 0.8)
            elif kind.startswith("pv_kwh:"):
                actual = history.energy_scaled("pv", t0, t1, 0.9)
            elif kind == "soc_pct:pre_window_hour":
                rec = history.get(ts(t0))
                actual = rec.soc_mean if rec is not None else None
            elif kind.startswith("soc_pct:"):
                actual = history.soc_at(t1, 1)
                expl = json.loads(r["explanation_json"] or "{}")
                target = expl.get("conditional_on_target_pct")
                if actual is not None and target is not None:
                    if abs(actual - target) > 3.0:
                        actual, status, note = None, "VOID_SCENARIO", (
                            f"the planned {target:.0f}% charge target was not what happened (SOC {actual:.0f}%); "
                            "that is a control decision, not a forecast error")
            if actual is not None:
                err = actual - r["predicted"]
                pct = (err / actual * 100.0) if abs(actual) > (0.5 if r["unit"] == "kWh" else 5.0) else None
                inb = None
                if r["band_low"] is not None and r["band_high"] is not None:
                    inb = 1 if r["band_low"] <= actual <= r["band_high"] else 0
                self.db.execute("UPDATE forecasts SET status='SCORED', actual=?, error=?, abs_error=?, pct_error=?, in_band=?, scored_utc=?, score_note=NULL WHERE forecast_id=?",
                                (actual, err, abs(err), pct, inb, _iso(now), r["forecast_id"]))
                done.append({"forecast_id": r["forecast_id"], "kind": kind, "predicted": r["predicted"], "actual": actual, "error": err})
            else:
                self.db.execute("UPDATE forecasts SET status=?, scored_utc=?, score_note=? WHERE forecast_id=?",
                                (status, _iso(now), note, r["forecast_id"]))
        self.db.commit()
        return done

    # --- read -----------------------------------------------------------------------------------------------
    def metrics(self, kind: str | None = None, since: datetime | None = None, group_by: str | None = None,
                min_lead_minutes: int | None = None) -> list[dict]:
        q = "SELECT * FROM forecasts WHERE status='SCORED'"
        args: list = []
        if kind:
            q += " AND kind=?"
            args.append(kind)
        if since:
            q += " AND horizon_end_utc >= ?"
            args.append(_iso(since))
        if min_lead_minutes is not None:
            q += " AND lead_minutes >= ?"
            args.append(min_lead_minutes)
        rows = self.db.execute(q, args).fetchall()
        groups: dict[tuple, list[sqlite3.Row]] = {}
        for r in rows:
            key = (r["kind"],) + ((r[group_by],) if group_by else ())
            groups.setdefault(key, []).append(r)
        out = []
        for key, rs in sorted(groups.items(), key=lambda kv: tuple(str(x) for x in kv[0])):
            errs = [r["error"] for r in rs]
            band = [r["in_band"] for r in rs if r["in_band"] is not None]
            pct = [abs(r["pct_error"]) for r in rs if r["pct_error"] is not None]
            out.append({
                "kind": key[0], **({group_by: key[1]} if group_by else {}), "n": len(rs),
                "mae": stats.mae(errs), "rmse": stats.rmse(errs), "bias": sum(errs) / len(errs),
                "coverage": (sum(band) / len(band)) if band else None, "band_nominal": BAND_NOMINAL,
                "mape_pct": (sum(pct) / len(pct)) if pct else None, "unit": rs[0]["unit"]})
        return out

    def insights(self, now: datetime, weeks: int = 10, min_n: int = 6) -> list[str]:
        """Plain-language, statistically guarded findings about systematic bias by weekday."""
        since = _iso(now - timedelta(weeks=weeks))
        rows = self.db.execute("SELECT * FROM forecasts WHERE status='SCORED' AND horizon_end_utc >= ? AND kind LIKE 'load_kwh:%' "
                               "AND lead_minutes >= 60", (since,)).fetchall()
        groups: dict[tuple[str, int], list[float]] = {}
        for r in rows:
            groups.setdefault((r["kind"], r["target_weekday"]), []).append(r["error"])
        names = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
        label = {"morning": "mornings", "cheap_window": "cheap-window nights", "evening": "evenings",
                 "day": "whole days", "to_next_cheap": "days (to the next cheap window)", "overnight": "nights",
                 "to_useful_pv": "pre-solar hours"}
        out = []
        for (kind, wd), errs in sorted(groups.items()):
            if len(errs) < min_n:
                continue
            m = sum(errs) / len(errs)
            sd = stats.rmse([e - m for e in errs]) if len(errs) > 1 else 0.0
            se = sd / (len(errs) ** 0.5) if sd > 0 else float("inf")
            # This scans ~7 weekdays x ~7 window kinds, so the bar is a multiple-comparison-corrected t-test, not "2 sigma"
            if abs(m) >= t_crit(len(errs) - 1) * se and abs(m) >= 0.3:
                k = kind.split(":", 1)[1]
                out.append(f"I have been {'under' if m > 0 else 'over'}estimating {names[wd]} {label.get(k, k)} by "
                           f"{abs(m):.1f} kWh (n={len(errs)}).")
        return out

    def counts(self) -> dict[str, int]:
        return {r["status"]: r["n"] for r in self.db.execute("SELECT status, COUNT(*) n FROM forecasts GROUP BY status")}

    def close(self) -> None:
        self.db.close()
