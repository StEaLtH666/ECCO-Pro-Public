"""Forecasts as issued, a 5-minute solar record, and the would-have-dumped log (work items D2 and D13; records only).

Why. The strict HIGH-confidence test (solar_trust.py) must score a forecast AS IT WAS ISSUED, hour by hour, against what the roof
really made, for BOTH forecast sources, and it must know when solar was held back. Today only a day total is kept (the 23:55
snapshot in ecco_pro.yaml), the scorecard keeps only the source the plan chose, and the history is hourly, which cannot show shade
or clipping. This module is the notebook for that evidence. It never changes a setting and nothing reads it to act.

Pure SQL over a DB-API connection the caller opens (the integration's store opens it inside its state folder; tests use an in-memory one). This
module imports no sqlite3, os or file module itself: the vendored engine may not (the boundary suite allows sqlite3 only in scorecard.py and the store).
No clock is read: every time is an argument. Three tables, each created on first use and checked for shape before every write:

  forecast_issued       one row per (issue time, source, target day, local hour): kWh, and the cautious / optimistic hourly figures
                        when the provider gives them. Written twice a day (evening and dawn) for each source.
  forecast_issued_day   the matching day totals as issued.
  solar_5min            one row per 5-minute bucket: the mean solar, house and grid power, battery level, and a held-back flag.
  would_dump_log        the evening record of would_dump.py and its next-day grade (work item D13).

Parsers (parse_solcast_periods, parse_wh_period) turn a provider's attribute payload into hourly rows. They never invent a
value: a negative, non-finite or unparseable figure, a naive time, or a gap makes the WHOLE payload a refused payload (the problem
codes are returned), so a half-read forecast can never be scored later as if it were complete.
"""

from __future__ import annotations

import json
import math
import re
from datetime import date, datetime, timedelta, timezone
from typing import Any, Iterable, Mapping, Sequence

from .timeutil import local_date, zone

SCHEMA_VERSION = 1
UTC = timezone.utc
SOURCE_PATTERN = r"[a-z0-9_]{1,24}"                 # a plain pattern string: the vendored engine may not call re.compile (the boundary suite)
RETENTION_DAYS = 800                           # PROPOSED: two summers of forecasts and five-minute sun, so a same-season comparison exists
MAX_PERIODS = 600                              # more rows than this is not a day or two of forecast periods
FIVE_MIN_S = 300
MIN_DAYLIGHT_BUCKETS = 36                      # SC-4: fewer daylight 5-minute buckets than this (three hours) is not a day for the held-back share
MIN_KNOWN_SHARE = 0.90                         # SC-4: at least this share of the daylight buckets must carry a held-back signal
MIN_WHOLE_DAY_HOURS = 6                        # SC-9: fewer hourly rows than this is never a whole day of forecast
PARTIAL_EDGE_SHARE = 0.35                      # SC-9: a SHORT day whose first or last hour is more than this share of its peak hour was cut off there
SITE_LATITUDE_DEG = 51.5                       # PROPOSED: the ECCO site default (intelligence/config.py); only a lower bound of the day length is needed
SOLAR_NOON_LOCAL = (12.0, 13.0)                # PROPOSED: local solar noon in Great Britain is about 12:00 in winter (GMT) and about 13:00 in summer (BST); R3B-SC-3 reads both

FORECAST_DDL = (
    "CREATE TABLE IF NOT EXISTS forecast_issued (issued_utc TEXT NOT NULL, source TEXT NOT NULL, target_day TEXT NOT NULL, "
    "hour_local INTEGER NOT NULL, kwh REAL NOT NULL, kwh_low REAL, kwh_high REAL, "
    "PRIMARY KEY (issued_utc, source, target_day, hour_local))",
    "CREATE TABLE IF NOT EXISTS forecast_issued_day (issued_utc TEXT NOT NULL, source TEXT NOT NULL, target_day TEXT NOT NULL, "
    "day_kwh REAL NOT NULL, day_low REAL, day_high REAL, hours INTEGER NOT NULL, PRIMARY KEY (issued_utc, source, target_day))",
)
FIVE_MIN_DDL = (
    "CREATE TABLE IF NOT EXISTS solar_5min (bucket_utc TEXT PRIMARY KEY, pv_w REAL, pv_n INTEGER NOT NULL DEFAULT 0, "
    "house_w REAL, house_n INTEGER NOT NULL DEFAULT 0, grid_w REAL, grid_n INTEGER NOT NULL DEFAULT 0, "
    "soc_pct REAL, soc_n INTEGER NOT NULL DEFAULT 0, held_back INTEGER NOT NULL DEFAULT 0, held_known INTEGER NOT NULL DEFAULT 0)",
)
WOULD_DUMP_DDL = (
    "CREATE TABLE IF NOT EXISTS would_dump_log (day TEXT PRIMARY KEY, recorded_utc TEXT NOT NULL, mode TEXT NOT NULL, "
    "would_run INTEGER NOT NULL, first_blocker TEXT, record_json TEXT NOT NULL, grade TEXT, grade_json TEXT, graded_utc TEXT)",
)
TABLES = {"forecast_issued": ("issued_utc", "source", "target_day", "hour_local", "kwh", "kwh_low", "kwh_high"),
          "forecast_issued_day": ("issued_utc", "source", "target_day", "day_kwh", "day_low", "day_high", "hours"),
          "solar_5min": ("bucket_utc", "pv_w", "pv_n", "house_w", "house_n", "grid_w", "grid_n", "soc_pct", "soc_n", "held_back",
                         "held_known"),
          "would_dump_log": ("day", "recorded_utc", "mode", "would_run", "first_blocker", "record_json", "grade", "grade_json",
                             "graded_utc")}
DDL = {"forecast_issued": FORECAST_DDL, "forecast_issued_day": FORECAST_DDL, "solar_5min": FIVE_MIN_DDL,
       "would_dump_log": WOULD_DUMP_DDL}


class RecordError(ValueError):
    """A refused write: the reason is a fixed code, never a value."""


def _num(v: object) -> bool:
    return isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v)


def _aware(t: object) -> bool:
    return isinstance(t, datetime) and t.tzinfo is not None and t.tzinfo.utcoffset(t) is not None


def _iso(t: datetime) -> str:
    return t.astimezone(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")


def table_status(db: Any, table: str) -> str:
    """MISSING, OK or INCOMPATIBLE (a table of that name with other columns)."""
    cols = [r[1] for r in db.execute(f"PRAGMA table_info({table})").fetchall()]
    if not cols:
        return "MISSING"
    return "OK" if tuple(cols) == TABLES[table] else "INCOMPATIBLE"


def ensure(db: Any, table: str) -> None:
    """Create the table when it is missing; refuse when a table of that name has another shape. Never alters anything."""
    if table not in TABLES:
        raise RecordError("UNKNOWN_TABLE")
    st = table_status(db, table)
    if st == "INCOMPATIBLE":
        raise RecordError("TABLE_INCOMPATIBLE")
    if st == "MISSING":
        for stmt in DDL[table]:
            db.execute(stmt)
        if table_status(db, table) != "OK":
            raise RecordError("TABLE_INCOMPATIBLE")


# ---------------------------------------------------------------------------------------------------------------------
# D2: forecasts as issued
# ---------------------------------------------------------------------------------------------------------------------

def _period_hours(starts: Sequence[datetime]) -> float | None:
    """The common period length in hours (0.5 or 1.0), from consecutive start times; None when it is not regular."""
    gaps = {round((b - a).total_seconds()) for a, b in zip(starts, starts[1:])}
    if len(gaps) != 1:
        return None
    g = gaps.pop()
    return {1800: 0.5, 3600: 1.0}.get(g)


def parse_solcast_periods(periods: object, tz_name: str) -> tuple[list[dict], list[str]]:
    """A Solcast-style list of {period_start, pv_estimate, pv_estimate10, pv_estimate90} (kW means; 30 or 60 minute periods) into hourly
    rows [{target_day, hour_local, kwh, kwh_low, kwh_high}], or ([], problems). The hourly low / high are the sum of the periods'
    own 10 / 90 percent figures: a CAUTIOUS-looking number but not a statistical bound of the hour, and it is recorded as such."""
    if not isinstance(periods, (list, tuple)) or not periods:
        return [], ["PERIODS_MISSING"]
    if len(periods) > MAX_PERIODS:
        return [], ["PERIODS_TOO_MANY"]
    tz = zone(tz_name)
    rows: list[tuple[datetime, float, float | None, float | None]] = []
    for p in periods:
        if not isinstance(p, Mapping):
            return [], ["PERIOD_NOT_A_MAPPING"]
        raw = p.get("period_start")
        try:
            t = datetime.fromisoformat(raw) if isinstance(raw, str) else raw
        except ValueError:
            return [], ["TIME_UNPARSEABLE"]
        if not _aware(t):
            return [], ["TIME_NOT_AWARE"]
        v = p.get("pv_estimate")
        if not _num(v) or v < 0:
            return [], ["VALUE_INVALID"]
        lo, hi = p.get("pv_estimate10"), p.get("pv_estimate90")
        if (lo is not None and (not _num(lo) or lo < 0)) or (hi is not None and (not _num(hi) or hi < 0)):
            return [], ["VALUE_INVALID"]
        rows.append((t.astimezone(UTC), float(v), None if lo is None else float(lo), None if hi is None else float(hi)))
    rows.sort(key=lambda r: r[0])
    if any(a[0] == b[0] for a, b in zip(rows, rows[1:])):
        return [], ["PERIOD_REPEATED"]
    h = _period_hours([r[0] for r in rows]) if len(rows) > 1 else 1.0
    if h is None:
        return [], ["PERIODS_NOT_REGULAR"]
    by_hour: dict[tuple[date, int], list[float | None]] = {}
    for t, v, lo, hi in rows:
        loc = t.astimezone(tz)
        acc = by_hour.setdefault((loc.date(), loc.hour), [0.0, 0.0, 0.0, 0, 0])
        acc[0] += v * h
        if lo is not None:
            acc[1] += lo * h
            acc[3] += 1
        if hi is not None:
            acc[2] += hi * h
            acc[4] += 1
    out = []
    per_hour = int(round(1.0 / h))
    for (d, hr), a in sorted(by_hour.items()):
        out.append({"target_day": d.isoformat(), "hour_local": hr, "kwh": round(a[0], 4),
                    "kwh_low": round(a[1], 4) if a[3] == per_hour else None,
                    "kwh_high": round(a[2], 4) if a[4] == per_hour else None})
    return out, []


def parse_wh_period(mapping: object, tz_name: str) -> tuple[list[dict], list[str]]:
    """A Forecast.Solar-style mapping {ISO time with offset: Wh in that period} into hourly rows, or ([], problems). The period length
    is read from the spacing of the keys (30 or 60 minutes)."""
    if not isinstance(mapping, Mapping) or not mapping:
        return [], ["PERIODS_MISSING"]
    if len(mapping) > MAX_PERIODS:
        return [], ["PERIODS_TOO_MANY"]
    periods = []
    for k, wh in mapping.items():
        if not _num(wh) or wh < 0:
            return [], ["VALUE_INVALID"]
        try:
            t = datetime.fromisoformat(k) if isinstance(k, str) else k
        except ValueError:
            return [], ["TIME_UNPARSEABLE"]
        if not _aware(t):
            return [], ["TIME_NOT_AWARE"]
        periods.append((t.astimezone(UTC), float(wh) / 1000.0))
    periods.sort(key=lambda r: r[0])
    if any(a[0] == b[0] for a, b in zip(periods, periods[1:])):
        return [], ["PERIOD_REPEATED"]
    if len(periods) > 1 and _period_hours([p[0] for p in periods]) is None:
        return [], ["PERIODS_NOT_REGULAR"]
    tz = zone(tz_name)
    by_hour: dict[tuple[date, int], float] = {}
    for t, kwh in periods:
        loc = t.astimezone(tz)
        by_hour[(loc.date(), loc.hour)] = by_hour.get((loc.date(), loc.hour), 0.0) + kwh
    return [{"target_day": d.isoformat(), "hour_local": hr, "kwh": round(v, 4), "kwh_low": None, "kwh_high": None}
            for (d, hr), v in sorted(by_hour.items())], []


def daylight_hours(day: date, latitude_deg: float = SITE_LATITUDE_DEG) -> float:
    """The length of the day in hours from the sun's declination (a plain approximation, no refraction: it errs a little short, which is the
    direction this module needs). 0 in polar night, 24 in the midnight sun."""
    decl = math.radians(23.44) * math.sin(2.0 * math.pi * (284 + day.timetuple().tm_yday) / 365.0)
    x = -math.tan(math.radians(latitude_deg)) * math.tan(decl)
    return 2.0 * math.degrees(math.acos(max(-1.0, min(1.0, x)))) / 15.0


def _rows_day(rows: Sequence[Mapping]) -> date | None:
    """The one local date the rows carry in `target_day`, or None when they carry none, several or an unreadable one."""
    days = {r.get("target_day") for r in rows if isinstance(r, Mapping)}
    if len(days) != 1:
        return None
    try:
        return date.fromisoformat(next(iter(days)))
    except (TypeError, ValueError):
        return None


def _covers_daylight(hours: Sequence[int], when: date | None, latitude_deg: float) -> bool:
    """R3B-SC-3: do the listed hours (sorted, no gap) reach over every hour the sun can be up on `when`? The sun-up span is centred on local solar noon,
    which is taken anywhere between SOLAR_NOON_LOCAL[0] and [1] (winter against summer clock time), so the list must reach from the earliest possible first
    light to the latest possible last light: the stricter reading, which can only withhold a day total. With no date the longest day of the year at the
    latitude is the measure. A day with no sun at all (polar night) has nothing to cover."""
    if when is not None:
        day_h = daylight_hours(when, latitude_deg)
    else:
        day_h = max(daylight_hours(date(2001, 6, 21), latitude_deg), daylight_hours(date(2001, 12, 21), latitude_deg))
    if not day_h > 0.0:
        return True
    first_needed = max(0, math.floor(SOLAR_NOON_LOCAL[0] - day_h / 2.0))
    last_needed = min(23, math.ceil(SOLAR_NOON_LOCAL[1] + day_h / 2.0) - 1)
    return hours[0] <= first_needed and hours[-1] >= last_needed


def day_is_partial(rows: Sequence[Mapping], *, day: date | None = None, latitude_deg: float = SITE_LATITUDE_DEG) -> bool:
    """SC-9: True when one day's hourly rows cannot be a whole day of forecast. Three rules:
      * fewer than MIN_WHOLE_DAY_HOURS rows, or a gap in the hours: always partial;
      * the EDGE rule: a first or last hour of sun that is still more than PARTIAL_EDGE_SHARE of the day's peak hour means the list was cut off
        part-way through the sun (for example a forecast that starts at the hour it was issued in the afternoon). It is applied only when the
        day is also SHORT for its date, that is, the hours that carry sun (the first to the last row above zero) are fewer than the sun is up for
        (the whole hours of daylight at the site latitude on that date). Round 3, SC-4 (review): the dark zero rows at either end of a list are NOT
        counted, because a provider lists the dark hours as zeros and a list that runs from noon to 23:00 is twelve rows long yet holds only the
        afternoon. A whole winter day carries sun in about 8 rows, so a flat, dull whole day (edges at 40 or even 100 percent of a tiny peak) is
        not partial; a list that carries 6 or 9 hours of sun in June is far shorter than the day and is judged by its edges. Without a date
        (neither `day` nor one `target_day` on the rows) the edge rule always applies: that is the stricter reading, and it only ever withholds a
        day total;
      * a day of no sun at all (every row zero) is whole only when its rows reach over the sun-up hours of the date (R3B-SC-3, second round-3 review): a
        list that holds only dark hours (for example 16:00 to 23:00 or 00:00 to 06:00 in December) is a cut list, not a day of no sun, and must not be
        given a day total of 0 kWh. A list that covers the whole day (24 rows) is whole. Without a date the longest day of the year is the measure."""
    try:
        by = {int(r["hour_local"]): float(r["kwh"]) for r in rows}
    except (KeyError, TypeError, ValueError):
        return True
    hours = sorted(by)
    if len(hours) < MIN_WHOLE_DAY_HOURS or any(b - a != 1 for a, b in zip(hours, hours[1:])):
        return True
    lit = [h for h in hours if by[h] > 0]
    when = day if isinstance(day, date) else _rows_day(rows)
    if not lit:
        return not _covers_daylight(hours, when, latitude_deg)
    short = True if when is None else (lit[-1] - lit[0] + 1) < math.floor(daylight_hours(when, latitude_deg))
    if not short:
        return False
    peak = max(by.values())
    return by[lit[0]] > PARTIAL_EDGE_SHARE * peak or by[lit[-1]] > PARTIAL_EDGE_SHARE * peak


def record_forecast(db: Any, issued: datetime, source: str, hourly_rows: Iterable[Mapping]) -> dict:
    """Store one source's forecast as issued at `issued` (hourly rows from a parser). Idempotent per (issue time, source, day, hour).
    A day is stored only when ALL its rows are valid; returns {"hours": n, "days": n} and, when some days were cut off (day_is_partial), also
    "partial_days": their dates. The hourly rows of a partial day are kept (each hour is true), but NO day total is written for it (SC-9: a part
    day stored as the day's total would be scored later as if it were a whole day). Raises RecordError with a fixed code."""
    if not _aware(issued):
        raise RecordError("ISSUED_NOT_AWARE")
    if not isinstance(source, str) or not re.fullmatch(SOURCE_PATTERN, source):
        raise RecordError("SOURCE_NAME_INVALID")
    rows = list(hourly_rows)
    if not rows:
        raise RecordError("NO_ROWS")
    for r in rows:
        try:
            date.fromisoformat(r["target_day"])
        except (KeyError, TypeError, ValueError):
            raise RecordError("DAY_INVALID") from None
        if not (isinstance(r.get("hour_local"), int) and not isinstance(r.get("hour_local"), bool) and 0 <= r["hour_local"] <= 24) \
                or not _num(r.get("kwh")) or r["kwh"] < 0:
            raise RecordError("ROW_INVALID")
        for k in ("kwh_low", "kwh_high"):
            if r.get(k) is not None and (not _num(r[k]) or r[k] < 0):
                raise RecordError("ROW_INVALID")
    ensure(db, "forecast_issued")
    ensure(db, "forecast_issued_day")
    it = _iso(issued)
    days: dict[str, list[Mapping]] = {}
    for r in rows:
        days.setdefault(r["target_day"], []).append(r)
    n_hours = 0
    partial: list[str] = []
    try:
        for d, rs in days.items():
            seen = {r["hour_local"] for r in rs}
            if len(seen) != len(rs):
                raise RecordError("HOUR_REPEATED")
            for r in rs:
                db.execute("INSERT OR REPLACE INTO forecast_issued VALUES (?,?,?,?,?,?,?)",
                           (it, source, d, r["hour_local"], float(r["kwh"]), r.get("kwh_low"), r.get("kwh_high")))
                n_hours += 1
            if day_is_partial(rs, day=date.fromisoformat(d)):
                partial.append(d)
                continue
            lows = [r.get("kwh_low") for r in rs]
            highs = [r.get("kwh_high") for r in rs]
            db.execute("INSERT OR REPLACE INTO forecast_issued_day VALUES (?,?,?,?,?,?,?)",
                       (it, source, d, round(sum(float(r["kwh"]) for r in rs), 4),
                        round(sum(lows), 4) if all(x is not None for x in lows) else None,
                        round(sum(highs), 4) if all(x is not None for x in highs) else None, len(rs)))
        db.commit()
    except BaseException:
        db.rollback()
        raise
    out = {"hours": n_hours, "days": len(days)}
    if partial:
        out["partial_days"] = sorted(partial)
    return out


def forecast_as_issued(db: Any, source: str, target_day: date, *, before_utc: datetime) -> list[dict] | None:
    """The newest forecast of `source` for `target_day` that was issued at or before `before_utc`, as hourly rows ordered by hour. None
    when there is none (or the table does not exist). This is what a score must use: never a forecast issued after the decision."""
    if table_status(db, "forecast_issued") != "OK":
        return None
    row = db.execute("SELECT MAX(issued_utc) FROM forecast_issued WHERE source=? AND target_day=? AND issued_utc<=?",
                     (source, target_day.isoformat(), _iso(before_utc))).fetchone()
    if not row or row[0] is None:
        return None
    got = db.execute("SELECT hour_local, kwh, kwh_low, kwh_high FROM forecast_issued WHERE issued_utc=? AND source=? AND target_day=? "
                     "ORDER BY hour_local", (row[0], source, target_day.isoformat())).fetchall()
    part = day_is_partial([{"hour_local": h, "kwh": k} for h, k, _lo, _hi in got], day=target_day)      # SC-9: every row says so, so a part day is never read as a whole one
    return [{"issued_utc": row[0], "hour_local": h, "kwh": k, "kwh_low": lo, "kwh_high": hi, "partial_day": part} for h, k, lo, hi in got]


# ---------------------------------------------------------------------------------------------------------------------
# D2: the 5-minute solar record
# ---------------------------------------------------------------------------------------------------------------------

def bucket_start(t: datetime) -> datetime:
    """The start of the 5-minute bucket that holds `t` (aware UTC)."""
    if not _aware(t):
        raise RecordError("TIME_NOT_AWARE")
    u = t.astimezone(UTC)
    return u.replace(second=0, microsecond=0, minute=u.minute - u.minute % 5)


def record_sample(db: Any, at: datetime, *, pv_w: float | None = None, house_w: float | None = None,
                  grid_w: float | None = None, soc_pct: float | None = None, held_back: bool | None = None) -> str:
    """Fold one reading into its 5-minute bucket as a running mean (each field has its own sample count; an unread field adds
    nothing and is never stored as zero). `held_back` True marks the bucket as one where solar output was throttled; None adds no
    knowledge (held_known stays as it was). Returns the bucket key."""
    key = _iso(bucket_start(at))
    for name, v, lo, hi in (("pv_w", pv_w, 0.0, 100000.0), ("house_w", house_w, -100000.0, 100000.0),
                            ("grid_w", grid_w, -100000.0, 100000.0), ("soc_pct", soc_pct, 0.0, 100.0)):
        if v is not None and (not _num(v) or not lo <= v <= hi):
            raise RecordError("VALUE_INVALID")
    if held_back is not None and not isinstance(held_back, bool):
        raise RecordError("VALUE_INVALID")
    ensure(db, "solar_5min")
    db.execute("INSERT OR IGNORE INTO solar_5min (bucket_utc) VALUES (?)", (key,))
    for col, n_col, v in (("pv_w", "pv_n", pv_w), ("house_w", "house_n", house_w), ("grid_w", "grid_n", grid_w),
                          ("soc_pct", "soc_n", soc_pct)):
        if v is None:
            continue
        db.execute(f"UPDATE solar_5min SET {col}=(COALESCE({col},0)*{n_col}+?)/({n_col}+1), {n_col}={n_col}+1 WHERE bucket_utc=?",
                   (float(v), key))
    if held_back is not None:
        db.execute("UPDATE solar_5min SET held_back=MAX(held_back, ?), held_known=1 WHERE bucket_utc=?", (1 if held_back else 0, key))
    db.commit()
    return key


def five_min_rows(db: Any, start: datetime, end: datetime) -> list[dict]:
    """The buckets in [start, end), oldest first ([] when the table does not exist)."""
    if table_status(db, "solar_5min") != "OK":
        return []
    cols = TABLES["solar_5min"]
    got = db.execute(f"SELECT {','.join(cols)} FROM solar_5min WHERE bucket_utc>=? AND bucket_utc<? ORDER BY bucket_utc",
                     (_iso(start), _iso(end))).fetchall()
    return [dict(zip(cols, r)) for r in got]


def held_back_share(rows: Sequence[Mapping], *, min_pv_w: float = 50.0, min_daylight_buckets: int = MIN_DAYLIGHT_BUCKETS,
                    min_known_share: float = MIN_KNOWN_SHARE) -> float | None:
    """Of the daylight buckets in `rows` (solar above `min_pv_w`), the share that were marked held back, counted over the buckets that CARRY a
    held-back signal. None (not a clean day, not a dirty one: unknown) unless there are at least `min_daylight_buckets` daylight buckets and at
    least `min_known_share` of them carry the signal (SC-4: one known bucket among 144 must never read as an unclipped day: no signal is not
    'nothing was held back')."""
    if not (isinstance(min_daylight_buckets, int) and not isinstance(min_daylight_buckets, bool) and min_daylight_buckets >= 1
            and _num(min_known_share) and 0.0 < min_known_share <= 1.0):
        return None
    day = [r for r in rows if _num(r.get("pv_w")) and r["pv_w"] > min_pv_w]
    if len(day) < min_daylight_buckets:
        return None
    known = [r for r in day if r.get("held_known")]
    if not known or len(known) < min_known_share * len(day) - 1e-9:
        return None
    return sum(1 for r in known if r.get("held_back")) / len(known)


# ---------------------------------------------------------------------------------------------------------------------
# D13: the would-have-dumped log
# ---------------------------------------------------------------------------------------------------------------------

def record_would_dump(db: Any, record: Mapping, now: datetime) -> bool:
    """Store the evening record (once per day: a second record of the same day is refused so a rerun cannot rewrite the answer).
    Returns True when written. The record must pass would_dump.valid_record."""
    from . import would_dump as wd
    if not wd.valid_record(record):
        raise RecordError("RECORD_INVALID")
    if not _aware(now):
        raise RecordError("TIME_NOT_AWARE")
    ensure(db, "would_dump_log")
    text = json.dumps(record, sort_keys=True, separators=(",", ":"), allow_nan=False)
    if len(text.encode("utf-8")) > 16 * 1024:
        raise RecordError("RECORD_TOO_LARGE")
    cur = db.execute("INSERT OR IGNORE INTO would_dump_log (day, recorded_utc, mode, would_run, first_blocker, record_json) "
                     "VALUES (?,?,?,?,?,?)", (record["day"], _iso(now), record["mode"], 1 if record["verdict"]["run"] else 0,
                                              record["verdict"].get("first_blocker"), text))
    db.commit()
    return cur.rowcount == 1


def record_grade(db: Any, day: date, grade: Mapping, now: datetime) -> bool:
    """Attach the next-day grade to the day's record (once: a graded day is never regraded). True when written."""
    from . import would_dump as wd
    if not isinstance(grade, Mapping) or grade.get("schema") != wd.GRADE_SCHEMA or grade.get("grade") not in wd.GRADES:
        raise RecordError("GRADE_INVALID")
    if not _aware(now):
        raise RecordError("TIME_NOT_AWARE")
    if table_status(db, "would_dump_log") != "OK":
        return False
    cur = db.execute("UPDATE would_dump_log SET grade=?, grade_json=?, graded_utc=? WHERE day=? AND grade IS NULL",
                     (grade["grade"], json.dumps(dict(grade), sort_keys=True, separators=(",", ":"), allow_nan=False), _iso(now),
                      day.isoformat()))
    db.commit()
    return cur.rowcount == 1


def would_dump_rows(db: Any, start: date, end: date) -> list[dict]:
    """Records in [start, end) with their grade, oldest first ([] when the table does not exist)."""
    if table_status(db, "would_dump_log") != "OK":
        return []
    got = db.execute("SELECT day, recorded_utc, mode, would_run, first_blocker, record_json, grade, grade_json, graded_utc "
                     "FROM would_dump_log WHERE day>=? AND day<? ORDER BY day", (start.isoformat(), end.isoformat())).fetchall()
    out = []
    for r in got:
        out.append({"day": r[0], "recorded_utc": r[1], "mode": r[2], "would_run": bool(r[3]), "first_blocker": r[4],
                    "record": json.loads(r[5]), "grade": r[6], "grade_detail": None if r[7] is None else json.loads(r[7]),
                    "graded_utc": r[8]})
    return out


def retention(db: Any, now: datetime, days: int = RETENTION_DAYS) -> int:
    """Delete rows older than `days` from the forecast and 5-minute tables. The would-dump log is kept (it is small and is evidence)."""
    if not _aware(now) or not (isinstance(days, int) and not isinstance(days, bool) and days >= 30):
        raise RecordError("RETENTION_INVALID")
    cut = _iso(now - timedelta(days=days))
    n = 0
    for table, col in (("forecast_issued", "issued_utc"), ("forecast_issued_day", "issued_utc"), ("solar_5min", "bucket_utc")):
        if table_status(db, table) == "OK":
            n += db.execute(f"DELETE FROM {table} WHERE {col}<?", (cut,)).rowcount
    db.commit()
    return n


def local_day_of(t: datetime, tz_name: str) -> date:
    return local_date(t, zone(tz_name))
