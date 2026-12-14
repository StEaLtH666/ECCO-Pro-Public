"""A small stand-in for the parts of Home Assistant that tools/ha_stats/ha_stats.py talks to (SYNTHETIC; used by the offline suite only).

It mimics the REAL behaviour measured in Home Assistant 2026.12.2 (see the handover, "PROVEN IN REAL HA"):
  * recorder/import_statistics returns at once and the rows appear later (`import_delay` reads), hourly rows only, rows replace existing rows column by column;
  * recorder/clear_statistics with a range removes every row (hourly and 5 minute) whose period overlaps the range, without a range it removes the metadata too;
  * recorder/adjust_sum_statistics adds to the sum of every row from the start (hourly and 5 minute);
  * recorder/statistics_during_period: hour rows as stored; day and month rows reduce the hourly rows by LOCAL day or month, `change` is the sum of the
    last row of the bucket minus the sum of the last row before the (aligned) start, 0 when there is none, and the END is aligned UP to the end of the period
    that contains it (end at a local midnight returns the next day as well).
"""

from __future__ import annotations

from datetime import datetime, timedelta, timezone

HOUR = 3_600_000


class FakeHa:
    def __init__(self, tz_hours: int = 0, state: str = "RUNNING", version: str = "2026.12.2"):
        self.tz = timezone(timedelta(hours=tz_hours))
        self.config = {"state": state, "version": version, "time_zone": "UTC" if tz_hours == 0 else f"UTC{tz_hours:+d}"}
        self.meta: dict[str, dict] = {}
        self.hour: dict[str, dict[int, dict]] = {}
        self.five: dict[str, dict[int, dict]] = {}
        self.prefs: dict | None = None
        self.states: list[dict] = []
        self.queue: list[tuple[int, dict]] = []
        self.import_delay = 0              # reads before a queued write becomes visible
        self.reads = 0
        self.calls: list[str] = []
        self.imports = 0
        self.die_after_imports: int | None = None    # raise a connection error from the Nth import on, until revive()
        self.dead = False
        self.drop_imports = False          # accept the command but never write (an unconfirmed import)
        self.recorder = {"backlog": 0, "migration_in_progress": False, "recording": True, "thread_running": True}

    # -- test helpers -------------------------------------------------------------------------------------------
    def add_meta(self, sid: str, unit: str = "kWh", has_sum: bool = True, source: str = "recorder", unit_class: str | None = "energy") -> None:
        self.meta[sid] = {"statistic_id": sid, "source": source, "has_sum": has_sum, "has_mean": False, "mean_type": 0, "name": None, "unit_class": unit_class,
                          "statistics_unit_of_measurement": unit, "display_unit_of_measurement": unit}
        self.hour.setdefault(sid, {})
        self.five.setdefault(sid, {})

    def add_hours(self, sid: str, start_ms: int, per_hour, hours: int, state0: float = 1000.0, sum0: float = 0.0, skip=()) -> None:
        """Rows with a counter that rises by per_hour(i) kWh in hour i; `skip` = hour indexes without a row."""
        s, st = sum0, state0
        for i in range(hours):
            s += per_hour(i)
            st += per_hour(i)
            if i in skip:
                continue
            self.hour[sid][start_ms + i * HOUR] = {"state": st, "sum": s}

    def revive(self) -> None:
        self.dead = False
        self.die_after_imports = None

    def rows_of(self, sid: str) -> list[dict]:
        return [{"start": k, **v} for k, v in sorted(self.hour.get(sid, {}).items())]

    # -- the websocket command surface ----------------------------------------------------------------------------
    def call(self, msg: dict):
        from ha_stats_mod import HaError   # injected by the test module
        t = msg["type"]
        self.calls.append(t)
        if self.dead:
            raise HaError("connection lost: ConnectionResetError")
        if t == "get_config":
            return dict(self.config)
        if t == "recorder/info":
            return dict(self.recorder)
        if t == "get_states":
            return list(self.states)
        if t == "energy/get_prefs":
            if self.prefs is None:
                raise HaError("energy/get_prefs: not_found: no prefs", "not_found")
            return self.prefs
        if t == "recorder/get_statistics_metadata":
            ids = msg.get("statistic_ids")
            return [dict(m) for k, m in self.meta.items() if not ids or k in ids]
        if t == "recorder/statistics_during_period":
            self._tick()
            return self._read(msg)
        if t == "recorder/import_statistics":
            self.imports += 1
            if self.die_after_imports is not None and self.imports > self.die_after_imports:
                self.dead = True
                raise HaError("connection lost: ConnectionResetError")
            if not self.drop_imports:
                self.queue.append((self.import_delay, msg))
            return None
        if t == "recorder/clear_statistics":
            self._apply_clear(msg)
            return None
        if t == "recorder/adjust_sum_statistics":
            self.queue.append((self.import_delay, msg))
            return None
        raise HaError(f"{t}: unknown_command: unknown", "unknown_command")

    # -- internals ------------------------------------------------------------------------------------------------------------
    def _tick(self) -> None:
        self.reads += 1
        keep = []
        for delay, m in self.queue:
            if delay > 0:
                keep.append((delay - 1, m))
            else:
                self._apply(m)
        self.queue = keep

    def _apply(self, m: dict) -> None:
        if m["type"] == "recorder/import_statistics":
            md = m["metadata"]
            sid = md["statistic_id"]
            if sid not in self.meta:
                self.meta[sid] = {"statistic_id": sid, "source": md["source"], "has_sum": md["has_sum"], "has_mean": md.get("has_mean", False), "mean_type": md.get("mean_type", 0),
                                  "name": md["name"], "unit_class": md.get("unit_class"), "statistics_unit_of_measurement": md["unit_of_measurement"],
                                  "display_unit_of_measurement": md["unit_of_measurement"]}
            self.hour.setdefault(sid, {})
            self.five.setdefault(sid, {})
            for r in m["stats"]:
                ms = int(datetime.fromisoformat(r["start"]).timestamp() * 1000)
                assert ms % HOUR == 0
                self.hour[sid][ms] = {"state": r.get("state"), "sum": r.get("sum")}
        elif m["type"] == "recorder/adjust_sum_statistics":
            sid = m["statistic_id"]
            start = int(datetime.fromisoformat(m["start_time"]).timestamp() * 1000)
            for tbl in (self.five, self.hour):
                for k, v in tbl[sid].items():
                    if k >= (start if tbl is self.five else (start // HOUR) * HOUR):
                        v["sum"] += m["adjustment"]

    def _apply_clear(self, m: dict) -> None:
        self._tick_all()
        for sid in m["statistic_ids"]:
            if "start_time" in m:
                a = int(datetime.fromisoformat(m["start_time"]).timestamp() * 1000)
                b = int(datetime.fromisoformat(m["end_time"]).timestamp() * 1000)
                if sid in self.hour:
                    self.hour[sid] = {k: v for k, v in self.hour[sid].items() if not (k + HOUR > a and k < b)}
                    self.five[sid] = {k: v for k, v in self.five[sid].items() if not (k + 300000 > a and k < b)}
            else:
                self.meta.pop(sid, None)
                self.hour.pop(sid, None)
                self.five.pop(sid, None)

    def _tick_all(self) -> None:
        q, self.queue = self.queue, []
        for _d, m in q:
            self._apply(m)

    def _local_midnight(self, ms: int) -> int:
        d = datetime.fromtimestamp(ms / 1000, self.tz).replace(hour=0, minute=0, second=0, microsecond=0)
        return int(d.timestamp() * 1000)

    def _read(self, msg: dict) -> dict:
        sid = msg["statistic_ids"][0]
        period = msg["period"]
        types = set(msg.get("types") or ("change", "last_reset", "max", "mean", "min", "state", "sum"))
        if sid not in self.meta:
            return {}
        start = int(datetime.fromisoformat(msg["start_time"]).timestamp() * 1000)
        end = int(datetime.fromisoformat(msg["end_time"]).timestamp() * 1000) if "end_time" in msg else None
        if period == "5minute":
            rows = [{"start": k, "end": k + 300000, **{x: v[x] for x in ("state", "sum") if x in types}} for k, v in sorted(self.five[sid].items()) if k >= start and (end is None or k < end)]
            return {sid: rows} if rows else {}
        hourly = self.hour[sid]
        if period == "hour":
            rows = [{"start": k, "end": k + HOUR, **{x: v[x] for x in ("state", "sum") if x in types}} for k, v in sorted(hourly.items()) if k >= start and (end is None or k < end)]
            return {sid: rows} if rows else {}
        # day / month: align like Home Assistant
        loc = lambda ms: datetime.fromtimestamp(ms / 1000, self.tz)       # noqa: E731
        if period == "day":
            a = self._local_midnight(start)
            b = None if end is None else int((loc(end).replace(hour=0, minute=0, second=0, microsecond=0) + timedelta(days=1)).timestamp() * 1000)
            key = lambda ms: self._local_midnight(ms)                       # noqa: E731
            nxt = lambda ms: int((loc(ms) + timedelta(days=1)).timestamp() * 1000)   # noqa: E731
        else:
            a = int(loc(start).replace(day=1, hour=0, minute=0, second=0, microsecond=0).timestamp() * 1000)
            b = None if end is None else int(((loc(end).replace(day=28) + timedelta(days=4)).replace(day=1, hour=0, minute=0, second=0, microsecond=0)).timestamp() * 1000)
            key = lambda ms: int(loc(ms).replace(day=1, hour=0, minute=0, second=0, microsecond=0).timestamp() * 1000)   # noqa: E731
            nxt = lambda ms: int(((loc(ms).replace(day=28) + timedelta(days=4)).replace(day=1, hour=0, minute=0, second=0, microsecond=0)).timestamp() * 1000)   # noqa: E731
        sel = [(k, v) for k, v in sorted(hourly.items()) if k >= a and (b is None or k < b)]
        if not sel:
            return {}
        prev = [v["sum"] for k, v in sorted(hourly.items()) if k < a]
        prev_sum = prev[-1] if prev else 0.0
        buckets: dict[int, dict] = {}
        for k, v in sel:
            buckets[key(k)] = v                     # the last row of the bucket wins
        rows = []
        for bs in sorted(buckets):
            v = buckets[bs]
            row = {"start": bs, "end": nxt(bs)}
            if "sum" in types or "change" in types:
                if "sum" in types:
                    row["sum"] = v["sum"]
                if "change" in types:
                    row["change"] = v["sum"] - prev_sum
                prev_sum = v["sum"]
            if "state" in types:
                row["state"] = v["state"]
            rows.append(row)
        return {sid: rows}


class FakeTransport:
    def __init__(self, ha: FakeHa):
        self.ha = ha
        self.closed = False

    def call(self, msg: dict):
        return self.ha.call(msg)

    def close(self) -> None:
        self.closed = True
