#!/usr/bin/env python3
"""ECCO ha_stats: reuse of recorder long-term statistics through Home Assistant's OWN websocket commands (stdlib only).

Purpose. The ECCO Power Flow chart reads long-term statistics of six energy counters (the contract aliases sensor.ecco_energy_*_total). The
aliases are new, so their long periods start empty. This tool plans, applies, verifies and reverses a copy of the hourly sum statistics of OLD
statistic ids (the raw dongle total counters; optionally the retired legacy daily counters before them) into the new ids, keeping the `sum`
continuous so that the Energy dashboard and the chart see one counter.

Safety rules (each is enforced in code and pinned by tests):
  * ONLY websocket commands. Reads: get_config, get_states, recorder/info, recorder/get_statistics_metadata, recorder/statistics_during_period,
    energy/get_prefs. Writes: recorder/import_statistics, recorder/clear_statistics, recorder/adjust_sum_statistics. No SQL, no file access to
    any database, no REST call, no service call.
  * DRY RUN IS THE DEFAULT. `plan`, `inventory`, `verify` never write. A write needs `--yes-write` AND `--confirm-digest <digest printed by plan>`
    AND `--backup-dir`; the digest binds the owner's go to the exact plan that was reviewed.
  * REFUSES on any inconsistency: unit or unit class mismatch, a source that is not a sum statistic, a sum that falls, rows not on the hour,
    a gap above the limit, a negative or falling planned sum, a target whose rows disagree with the plan, an overlap where the two sources
    disagree, an Energy dashboard that would count the old and the new id twice, a recorder that is not ready.
  * IDEMPOTENT: the planned target rows are a pure function of the source rows; rows that already equal the plan are skipped, so a second run
    writes nothing and an interrupted run is resumed by running the same command again.
  * BACKS UP whatever it could change (the whole target series and metadata) before the first write, with a SHA-256 manifest, and has a
    REVERSAL (`rollback`) that clears exactly the imported hour range, undoes a bridge, and restores overwritten rows from the backup.
  * The websocket token is read from a file or from SUPERVISOR_TOKEN, is only ever sent in the auth message, and is never printed or logged.

Why a `bridge` step exists (MEASURED in real Home Assistant 2026.12.2, see the handover): the recorder continues the running sum of a sensor
from its latest SHORT-TERM (5 minute) row, never from the long-term rows. A new alias has no short-term rows, so its first live row starts
at sum 0 and the imported rows (which end at a positive sum) are followed by a fall. `bridge` lifts the live rows with
recorder/adjust_sum_statistics so that the first live hour's change equals the counter difference since the last imported row.

Typical use (dry run first; nothing is written until --yes-write):
    python ha_stats.py plan   --url http://127.0.0.1:8123 --token-file TOKEN --preset ecco-energy [--device-prefix SITE]
    python ha_stats.py apply  ... --backup-dir BK --confirm-digest <digest> --yes-write
    python ha_stats.py bridge ... --run-dir BK/<run> --confirm-digest <digest> --yes-write
    python ha_stats.py verify ... --run-dir BK/<run>
    python ha_stats.py rollback ... --run-dir BK/<run> --yes-write
Exit codes: 0 ok, 1 refused (inconsistency), 2 bad arguments, 3 Home Assistant error or no connection, 4 verification failed, 5 interrupted (run again to resume).
"""

from __future__ import annotations

import argparse
import base64
import hashlib
import json
import math
import os
import re
import socket
import ssl
import struct
import sys
import time
import urllib.parse
from datetime import datetime, timedelta, timezone

VERSION = "0.1.0"
HOUR_MS = 3_600_000
DAY_MS = 24 * HOUR_MS
EPS = 1e-9                      # equality of two stored floats (the recorder keeps double precision)
READ_TYPES = frozenset({"get_config", "get_states", "recorder/info", "recorder/get_statistics_metadata",
                        "recorder/statistics_during_period", "energy/get_prefs"})
WRITE_TYPES = frozenset({"recorder/import_statistics", "recorder/clear_statistics", "recorder/adjust_sum_statistics"})
DEFAULT_ALLOWED_HOSTS = ("127.0.0.1", "localhost", "::1", "supervisor")
WS_GUID = "258EAFA5-E914-47DA-95CA-C5AB0DC85B11"
ID_RE = re.compile(r"^[a-z0-9_]+\.[a-z0-9_]+$")
ISO_NOW_RE = re.compile(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}")

# The preset: the six contract aliases and the raw dongle counter each one copies (repository form of the dongle ids; the operator passes
# --device-prefix for the site's prefix at run time, so no site value is stored in this repository). Pinned against the package by a test.
PRESET_ECCO_ENERGY = (
    ("sensor.ecco_energy_pv_total", "ecco_clock_dongle_ecco_total_pv_energy"),
    ("sensor.ecco_energy_load_total", "ecco_clock_dongle_ecco_total_load_energy"),
    ("sensor.ecco_energy_battery_charge_total", "ecco_clock_dongle_ecco_total_battery_charge"),
    ("sensor.ecco_energy_battery_discharge_total", "ecco_clock_dongle_ecco_total_battery_discharge"),
    ("sensor.ecco_energy_grid_import_total", "ecco_clock_dongle_ecco_total_grid_import"),
    ("sensor.ecco_energy_grid_export_total", "ecco_clock_dongle_ecco_total_grid_export"),
)


class Refused(Exception):
    """A rule of the tool stopped the operation (exit 1). `code` is a stable reason code."""

    def __init__(self, code: str, detail: str = ""):
        super().__init__(f"{code}: {detail}" if detail else code)
        self.code, self.detail = code, detail


class HaError(Exception):
    """Home Assistant answered with an error, or the connection failed (exit 3)."""

    def __init__(self, message: str, code: str = ""):
        super().__init__(message)
        self.code = code


class Interrupted(Exception):
    """The connection was lost or a write was not confirmed in time; nothing further was written. Run the same command again (exit 5)."""


# ===========================================================================================================
# 1. time helpers
# ===========================================================================================================
def iso_utc(ms: int) -> str:
    return datetime.fromtimestamp(ms / 1000.0, timezone.utc).strftime("%Y-%m-%dT%H:%M:%S+00:00")


def parse_iso_ms(text: str) -> int:
    t = str(text).strip().replace("Z", "+00:00")
    d = datetime.fromisoformat(t)
    if d.tzinfo is None:
        raise ValueError(f"time {text!r} has no time zone")
    return int(round(d.timestamp() * 1000))


def hour_floor(ms: int) -> int:
    return (ms // HOUR_MS) * HOUR_MS


def same(a, b, tol: float = EPS) -> bool:
    if a is None or b is None:
        return a is None and b is None
    return abs(a - b) <= tol * max(1.0, abs(a), abs(b))


# ===========================================================================================================
# 2. websocket transport (stdlib; RFC 6455 client; text frames; ws and wss)
# ===========================================================================================================
class WsTransport:
    """One authenticated websocket connection. `call` sends one command and returns its result (or raises HaError)."""

    def __init__(self, base_url: str, token: str, allowed_hosts=DEFAULT_ALLOWED_HOSTS, timeout: float = 60.0):
        u = urllib.parse.urlparse(base_url)
        if u.scheme not in ("http", "https", "ws", "wss") or not u.hostname or u.username or u.query or u.fragment:
            raise ValueError("url must look like http://127.0.0.1:8123 or http://supervisor/core")
        if u.hostname not in allowed_hosts:
            raise ValueError(f"host {u.hostname!r} is not allowed (allowed: {', '.join(allowed_hosts)}); add it with --allow-host if it is yours")
        self.tls = u.scheme in ("https", "wss")
        self.host = u.hostname
        self.port = u.port or (443 if self.tls else 80)
        path = u.path.rstrip("/")
        self.path = (path + "/websocket") if path else "/api/websocket"
        self.token, self.timeout = token, timeout
        self.sock = None
        self.buf = b""
        self.next_id = 1

    # -- connection ----------------------------------------------------------------------------------
    def connect(self) -> "WsTransport":
        try:
            raw = socket.create_connection((self.host, self.port), timeout=self.timeout)
            if self.tls:
                raw = ssl.create_default_context().wrap_socket(raw, server_hostname=self.host)
            self.sock = raw
            key = base64.b64encode(os.urandom(16)).decode("ascii")
            self.sock.sendall((f"GET {self.path} HTTP/1.1\r\nHost: {self.host}:{self.port}\r\nUpgrade: websocket\r\nConnection: Upgrade\r\n"
                               f"Sec-WebSocket-Key: {key}\r\nSec-WebSocket-Version: 13\r\n\r\n").encode("ascii"))
            head = b""
            while b"\r\n\r\n" not in head:
                chunk = self.sock.recv(4096)
                if not chunk:
                    raise HaError("handshake closed")
                head += chunk
            head, _, self.buf = head.partition(b"\r\n\r\n")
            want = base64.b64encode(hashlib.sha1((key + WS_GUID).encode("ascii")).digest())
            if b" 101 " not in head.split(b"\r\n", 1)[0] or want not in head:
                raise HaError("websocket handshake refused")
            if self._recv().get("type") != "auth_required":
                raise HaError("unexpected greeting")
            self._send({"type": "auth", "access_token": self.token})
            if self._recv().get("type") != "auth_ok":
                raise HaError("authentication refused")
        except (OSError, ssl.SSLError) as exc:
            raise HaError(f"cannot connect to {self.host}:{self.port}: {type(exc).__name__}") from None
        return self

    def close(self) -> None:
        if self.sock is not None:
            try:
                self.sock.close()
            except OSError:
                pass
            self.sock = None

    # -- framing -------------------------------------------------------------------------------------
    def _send(self, obj: dict, opcode: int = 0x1) -> None:
        payload = obj if isinstance(obj, bytes) else json.dumps(obj, separators=(",", ":")).encode("utf-8")
        mask = os.urandom(4)
        n = len(payload)
        head = bytes([0x80 | opcode])
        head += bytes([0x80 | n]) if n < 126 else bytes([0x80 | 126]) + struct.pack(">H", n) if n < 65536 else bytes([0x80 | 127]) + struct.pack(">Q", n)
        self.sock.sendall(head + mask + bytes(b ^ mask[i % 4] for i, b in enumerate(payload)))

    def _exact(self, n: int) -> bytes:
        while len(self.buf) < n:
            chunk = self.sock.recv(max(65536, n - len(self.buf)))
            if not chunk:
                raise HaError("connection closed")
            self.buf += chunk
        out, self.buf = self.buf[:n], self.buf[n:]
        return out

    def _recv(self) -> dict:
        msg = b""
        while True:
            b0, b1 = self._exact(2)
            op, n = b0 & 0x0F, b1 & 0x7F
            if n == 126:
                n = struct.unpack(">H", self._exact(2))[0]
            elif n == 127:
                n = struct.unpack(">Q", self._exact(8))[0]
            data = self._exact(n)
            if op == 8:
                raise HaError("connection closed")
            if op == 9:
                self._send(data, 0xA)
                continue
            if op in (0, 1):
                msg += data
                if b0 & 0x80:
                    return json.loads(msg.decode("utf-8"))

    # -- one command ---------------------------------------------------------------------------------
    def call(self, msg: dict):
        if self.sock is None:
            raise HaError("not connected")
        mid, self.next_id = self.next_id, self.next_id + 1
        body = dict(msg)
        body["id"] = mid
        try:
            self._send(body)
            while True:
                m = self._recv()
                if m.get("id") == mid and m.get("type") == "result":
                    break
        except (OSError, ssl.SSLError) as exc:
            raise HaError(f"connection lost: {type(exc).__name__}") from None
        if not m.get("success"):
            err = m.get("error") or {}
            raise HaError(f"{msg.get('type')}: {err.get('code', 'error')}: {str(err.get('message', ''))[:200]}", str(err.get("code", "")))
        return m.get("result")


class Ha:
    """The only door to Home Assistant: an allow-list of command types, a write switch, and a call log (types and ids only)."""

    def __init__(self, transport, allow_write: bool = False):
        self.transport = transport
        self.allow_write = allow_write
        self.calls: list[dict] = []

    def call(self, msg: dict):
        t = msg.get("type")
        if t in WRITE_TYPES:
            if not self.allow_write:
                raise Refused("WRITE_NOT_ALLOWED", f"{t} needs --yes-write")
        elif t not in READ_TYPES:
            raise Refused("COMMAND_NOT_ALLOWED", str(t))
        ids = msg.get("statistic_ids") or ([msg["statistic_id"]] if "statistic_id" in msg else None) or ([msg["metadata"]["statistic_id"]] if "metadata" in msg else [])
        self.calls.append({"type": t, "ids": ids, "period": msg.get("period"), "rows": len(msg["stats"]) if "stats" in msg else None})
        return self.transport.call(msg)

    # -- reads ---------------------------------------------------------------------------------------
    def config(self) -> dict:
        return self.call({"type": "get_config"})

    def recorder_info(self) -> dict:
        return self.call({"type": "recorder/info"})

    def metadata(self, ids) -> dict:
        res = self.call({"type": "recorder/get_statistics_metadata", "statistic_ids": list(ids)}) or []
        return {m["statistic_id"]: m for m in res}

    def rows(self, sid: str, start_ms: int, end_ms: int | None, period: str = "hour", types=("state", "sum")) -> list[dict]:
        msg = {"type": "recorder/statistics_during_period", "start_time": iso_utc(start_ms), "statistic_ids": [sid], "period": period, "types": list(types)}
        if end_ms is not None:
            msg["end_time"] = iso_utc(end_ms)
        res = self.call(msg) or {}
        out = []
        for r in res.get(sid, []):
            row = {"start": int(r["start"]), "end": int(r["end"])}
            for k in ("state", "sum", "change", "mean", "min", "max"):
                if k in r:
                    row[k] = None if r[k] is None else float(r[k])
            out.append(row)
        out.sort(key=lambda x: x["start"])
        return out

    def states(self) -> dict:
        return {s["entity_id"]: s for s in (self.call({"type": "get_states"}) or [])}

    def energy_prefs(self) -> dict:
        try:
            return self.call({"type": "energy/get_prefs"}) or {}
        except HaError as exc:
            if exc.code == "not_found":
                return {}
            raise

    # -- writes (only with allow_write) ----------------------------------------------------------------
    def import_rows(self, meta: dict, rows: list[dict]) -> None:
        stats = []
        for r in rows:
            s = {"start": iso_utc(r["start"]), "state": r["state"], "sum": r["sum"]}
            stats.append(s)
        self.call({"type": "recorder/import_statistics", "metadata": meta, "stats": stats})

    def clear_range(self, sid: str, start_ms: int, end_ms: int) -> None:
        self.call({"type": "recorder/clear_statistics", "statistic_ids": [sid], "start_time": iso_utc(start_ms), "end_time": iso_utc(end_ms)})

    def clear_all(self, sid: str) -> None:
        self.call({"type": "recorder/clear_statistics", "statistic_ids": [sid]})

    def adjust(self, sid: str, start_ms: int, delta: float, unit: str | None) -> None:
        self.call({"type": "recorder/adjust_sum_statistics", "statistic_id": sid, "start_time": iso_utc(start_ms), "adjustment": delta,
                   "adjustment_unit_of_measurement": unit})


# ===========================================================================================================
# 3. pure helpers: series checks, planning (no network)
# ===========================================================================================================
def check_series(rows: list[dict], label: str, lo: int | None = None, hi: int | None = None) -> list[dict]:
    """Rows within [lo, hi) must be on the hour, unique, complete (state and sum) and have a non-falling sum. Raises Refused."""
    seen = set()
    prev = None
    out = []
    for r in sorted(rows, key=lambda x: x["start"]):
        s = r["start"]
        if (lo is not None and s < lo) or (hi is not None and s >= hi):
            continue
        if s % HOUR_MS:
            raise Refused("ROW_NOT_ON_THE_HOUR", f"{label} {iso_utc(s)}")
        if s in seen:
            raise Refused("DUPLICATE_ROW", f"{label} {iso_utc(s)}")
        seen.add(s)
        for k in ("state", "sum"):
            v = r.get(k)
            if v is None or not math.isfinite(v):
                raise Refused("ROW_INCOMPLETE", f"{label} {iso_utc(s)} has no usable {k}")
        if prev is not None and r["sum"] < prev["sum"] - 1e-7:
            raise Refused("SOURCE_SUM_DECREASES", f"{label} {iso_utc(s)}: sum {r['sum']:.6g} after {prev['sum']:.6g} (a reset or a cleared statistic; limit the range with --until / a segment `to` before it)")
        prev = r
        out.append(r)
    return out


def gaps_of(rows: list[dict]) -> list[dict]:
    out = []
    for a, b in zip(rows, rows[1:]):
        if b["start"] - a["start"] > HOUR_MS:
            out.append({"from": a["start"] + HOUR_MS, "to": b["start"], "hours": (b["start"] - a["start"]) // HOUR_MS - 1})
    return out


def canonical(obj) -> str:
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=True)


def digest_of(obj) -> str:
    return hashlib.sha256(canonical(obj).encode("ascii")).hexdigest()


def build_series(segments: list[dict]) -> tuple[list[dict], list[dict]]:
    """Compose the target series from ordered segments. Each segment: {source, rows (checked, in window), prev_sum (source sum just before its first row or 0),
    state_mode 'copy'|'reconstruct'}. Returns (rows, notes). Sums are cumulative increments from 0; states are copied (last segment) or reconstructed backwards."""
    rows: list[dict] = []
    notes: list[dict] = []
    running = 0.0
    seg_rows: list[list[dict]] = []
    for sg in segments:
        prev = sg["prev_sum"]
        cur = []
        for r in sg["rows"]:
            running += r["sum"] - prev
            prev = r["sum"]
            cur.append({"start": r["start"], "sum": running, "src_state": r["state"]})
        seg_rows.append(cur)
    # states: walk backwards from the last row; 'copy' segments keep the source state, 'reconstruct' segments continue the counter backwards
    next_state = None
    next_sum = None
    for sg, cur in zip(reversed(segments), reversed(seg_rows)):
        for r in reversed(cur):
            if sg["state_mode"] == "copy" or next_state is None:
                r["state"] = r["src_state"]
            else:
                r["state"] = next_state - (next_sum - r["sum"])
            next_state, next_sum = r["state"], r["sum"]
    for cur in seg_rows:
        for r in cur:
            r.pop("src_state", None)
            rows.append(r)
    return rows, notes


def compare_overlap(older: list[dict], newer: list[dict], tol_abs: float, tol_rel: float, block_h: int = 24) -> dict:
    """Do two sources measure the same quantity? Over the hours both have rows, compare the energy per block of `block_h` hours."""
    na = {r["start"]: r for r in newer}
    hrs = [r for r in older if r["start"] in na]
    if len(hrs) < 2 * block_h:
        return {"compared_blocks": 0, "bad_blocks": 0, "note": "overlap shorter than two blocks: not compared"}
    bad = 0
    blocks = 0
    tot_a = tot_b = 0.0
    i = 0
    while i + block_h < len(hrs):
        a0, a1 = hrs[i], hrs[i + block_h]
        if a1["start"] - a0["start"] != block_h * HOUR_MS:          # a gap inside the block: skip it
            i += 1
            continue
        da = a1["sum"] - a0["sum"]
        db = na[a1["start"]]["sum"] - na[a0["start"]]["sum"]
        tot_a += da
        tot_b += db
        blocks += 1
        if abs(da - db) > max(tol_abs, tol_rel * max(abs(da), abs(db))):
            bad += 1
        i += block_h
    return {"compared_blocks": blocks, "bad_blocks": bad, "old_total": round(tot_a, 6), "new_total": round(tot_b, 6)}


def make_plan(pair: dict, *, src: dict, src_meta: dict, dst_meta: dict | None, dst_rows: list[dict], now_ms: int, opts: dict, dst_short: list[dict] | None = None) -> dict:
    """Plan one pair. Pure. `pair` = {target, segments:[{source, from_ms, to_ms, state_mode}]}. `src[source]` = all hourly rows of that source.
    Returns a JSON-able plan with status OK / NOOP / REFUSED. Never raises for a rule violation: the reasons list carries them."""
    reasons: list[dict] = []
    warnings: list[dict] = []
    tgt = pair["target"]
    unit = opts.get("unit", "kWh")
    plan = {"target": tgt, "until": None, "segments": [], "status": "OK", "reasons": reasons, "warnings": warnings, "rows": [], "to_write": [], "present": 0,
            "overwrite": [], "meta": None, "meta_exists": dst_meta is not None, "bridge": {"needed": False}, "gaps": [], "overlap": []}

    def refuse(code, detail=""):
        reasons.append({"code": code, "detail": detail})

    until_excl = opts.get("until_ms") if opts.get("until_ms") is not None else hour_floor(now_ms)
    max_gap = int(opts.get("max_gap_hours", 24))
    plan["until"] = until_excl
    # -- metadata checks ---------------------------------------------------------------------------------
    first_meta = None
    for sg in pair["segments"]:
        m = src_meta.get(sg["source"])
        if m is None:
            refuse("SOURCE_MISSING", f"{sg['source']} has no statistics metadata")
            continue
        if not m.get("has_sum"):
            refuse("SOURCE_NOT_SUM", f"{sg['source']} has no sum statistic")
        su = m.get("statistics_unit_of_measurement")
        if su != unit:
            refuse("UNIT_MISMATCH", f"{sg['source']} is stored in {su!r}, the plan is in {unit!r}")
        if m.get("unit_class") not in (None, "energy"):
            refuse("UNIT_CLASS_MISMATCH", f"{sg['source']} unit class {m.get('unit_class')!r}")
        first_meta = first_meta or m
    if dst_meta is not None:
        if not dst_meta.get("has_sum"):
            refuse("TARGET_NOT_SUM", f"{tgt} has no sum statistic")
        if dst_meta.get("statistics_unit_of_measurement") != unit:
            refuse("UNIT_MISMATCH", f"{tgt} is stored in {dst_meta.get('statistics_unit_of_measurement')!r}, the plan is in {unit!r}")
        if dst_meta.get("unit_class") not in (None, "energy"):
            refuse("UNIT_CLASS_MISMATCH", f"{tgt} unit class {dst_meta.get('unit_class')!r}")
        if dst_meta.get("source") != "recorder":
            refuse("TARGET_NOT_RECORDER", f"{tgt} source is {dst_meta.get('source')!r}")
    if reasons:
        plan["status"] = "REFUSED"
        return plan
    plan["meta"] = {"has_mean": False, "mean_type": 0, "has_sum": True, "name": None, "source": "recorder", "statistic_id": tgt, "unit_class": "energy", "unit_of_measurement": unit}

    # -- segment windows and source checks --------------------------------------------------------------------
    segs = pair["segments"]
    built = []
    for k, sg in enumerate(segs):
        rows_all = sorted(src[sg["source"]], key=lambda r: r["start"])
        if not rows_all:
            refuse("SOURCE_EMPTY", f"{sg['source']} has no hourly rows")
            continue
        lo = sg.get("from_ms")
        if k == 0 and opts.get("since_ms") is not None:
            lo = max(lo or 0, opts["since_ms"])
        lo = max(lo if lo is not None else rows_all[0]["start"], rows_all[0]["start"])
        hi = sg.get("to_ms")
        hi = min(hi if hi is not None else until_excl, until_excl)
        try:
            win = check_series(rows_all, sg["source"], lo, hi)
        except Refused as exc:
            refuse(exc.code, exc.detail)
            continue
        if not win:
            refuse("SOURCE_WINDOW_EMPTY", f"{sg['source']} has no rows in [{iso_utc(lo)}, {iso_utc(hi)})")
            continue
        before = [r for r in rows_all if r["start"] < win[0]["start"]]
        prev_sum = before[-1]["sum"] if before else 0.0
        built.append({"source": sg["source"], "rows": win, "prev_sum": prev_sum, "state_mode": sg.get("state_mode") or ("copy" if k == len(segs) - 1 else "reconstruct")})
        plan["segments"].append({"source": sg["source"], "first": win[0]["start"], "last": win[-1]["start"], "rows": len(win), "state_mode": built[-1]["state_mode"]})
        g = gaps_of(win)
        for x in g:
            plan["gaps"].append({"source": sg["source"], **x})
            if x["hours"] > max_gap and not opts.get("allow_gaps"):
                refuse("GAP_TOO_LARGE", f"{sg['source']}: {x['hours']} missing hours from {iso_utc(x['from'])} (limit {max_gap}; --allow-gaps accepts it knowingly)")
            else:
                warnings.append({"code": "GAP", "detail": f"{sg['source']}: {x['hours']} missing hours from {iso_utc(x['from'])}: their energy lands in the next row's change"})
        resets = sum(1 for a, b in zip(win, win[1:]) if b["state"] < a["state"] - 1e-7)
        if resets and sg.get("state_mode") != "reconstruct" and k == len(segs) - 1:
            warnings.append({"code": "COUNTER_RESETS", "detail": f"{sg['source']}: {resets} state drops (counter resets); the sum is continuous and is copied"})
    if reasons:
        plan["status"] = "REFUSED"
        return plan
    for a, b in zip(built, built[1:]):
        if b["rows"][0]["start"] - a["rows"][-1]["start"] > HOUR_MS:
            refuse("SEGMENT_GAP", f"segments {a['source']} and {b['source']} are not contiguous at {iso_utc(a['rows'][-1]['start'])}")
        # the later source must agree with the earlier one over the hours both have
        ov = compare_overlap(sorted(src[a["source"]], key=lambda r: r["start"]), sorted(src[b["source"]], key=lambda r: r["start"]),
                             opts.get("overlap_tol_abs", 0.6), opts.get("overlap_tol_rel", 0.04))
        ov.update({"older": a["source"], "newer": b["source"]})
        plan["overlap"].append(ov)
        if ov.get("compared_blocks"):
            frac = ov["bad_blocks"] / ov["compared_blocks"]
            if frac > opts.get("overlap_bad_fraction", 0.1):
                refuse("OVERLAP_DISAGREES", f"{a['source']} and {b['source']} disagree in {ov['bad_blocks']} of {ov['compared_blocks']} 24 h blocks (not the same quantity?)")
        else:
            warnings.append({"code": "OVERLAP_NOT_COMPARED", "detail": f"{a['source']} / {b['source']}: {ov.get('note', 'no overlap')}"})
    if reasons:
        plan["status"] = "REFUSED"
        return plan

    # -- the planned series ---------------------------------------------------------------------------------------
    series, _ = build_series(built)
    first_ms, last_ms = series[0]["start"], series[-1]["start"]
    # anchor: a target row strictly before the first planned hour continues the sum from there
    t_sorted = sorted(dst_rows, key=lambda r: r["start"])
    before_t = [r for r in t_sorted if r["start"] < first_ms]
    anchor = before_t[-1]["sum"] if before_t else 0.0
    if anchor:
        for r in series:
            r["sum"] += anchor
        warnings.append({"code": "ANCHORED", "detail": f"the target has {len(before_t)} rows before {iso_utc(first_ms)}; the sums continue from {anchor:.6g}"})
    # negative / falling sum guards
    if any(r["sum"] < -1e-7 for r in series):
        refuse("NEGATIVE_SUM", "a planned sum is negative (a negative sum before the import range?)")
    if any(b["sum"] < a["sum"] - 1e-7 for a, b in zip(series, series[1:])):
        refuse("DECREASING_SUM", "a planned sum falls")
    plan["rows"] = series
    plan["range"] = {"first": first_ms, "last": last_ms, "rows": len(series)}
    plan["rebase"] = {"anchor": anchor}

    # -- the target's existing rows in and after the range ----------------------------------------------------------
    t_in = {r["start"]: r for r in t_sorted if r["start"] >= first_ms}
    short_first = hour_floor(min(r["start"] for r in dst_short)) if dst_short else None      # live data that exists only as 5 minute rows
    bound = None                                        # first target row that is NOT the planned one: live data starts here
    present = 0
    to_write = []
    overwrite = []
    for r in series:
        e = t_in.get(r["start"])
        if e is None:
            to_write.append(r)
        elif same(e["sum"], r["sum"], 1e-9) and same(e["state"], r["state"], 1e-9):
            present += 1
        elif opts.get("overwrite"):
            overwrite.append({"planned": r, "existing": e})
            to_write.append(r)
        elif bound is None:
            bound = r["start"]
    if short_first is not None and short_first >= first_ms and (bound is None or short_first < bound):
        bound = short_first
        to_write = [r for r in to_write if r["start"] < bound]
    if bound is not None:
        # live data from `bound`: import only rows before it, never touch the live rows; the join needs a bridge
        to_write = [r for r in to_write if r["start"] < bound]
        plan["rows"] = [r for r in series if r["start"] < bound]
        if not plan["rows"]:
            refuse("NOTHING_BEFORE_LIVE", f"the target's live data starts at {iso_utc(bound)}, before the first hour to import")
            plan["status"] = "REFUSED"
            return plan
        plan["range"] = {"first": first_ms, "last": plan["rows"][-1]["start"], "rows": len(plan["rows"])}
        plan["bridge"] = {"needed": True, "live_first": bound}
        warnings.append({"code": "LIVE_ROWS", "detail": f"the target has its own rows from {iso_utc(bound)}; the import stops before them and `bridge` joins the sums"})
        # overlap consistency with the live rows: compare the change per hour from the second live hour on
        sname = built[-1]["source"]
        srcmap = {r["start"]: r for r in sorted(src[sname], key=lambda r: r["start"])}
        live = [r for r in t_sorted if r["start"] >= bound]
        bad = chk = 0
        for a, b in zip(live, live[1:]):
            if b["start"] - a["start"] == HOUR_MS and a["start"] in srcmap and b["start"] in srcmap:
                chk += 1
                if abs((b["sum"] - a["sum"]) - (srcmap[b["start"]]["sum"] - srcmap[a["start"]]["sum"])) > opts.get("live_tol", 0.15):
                    bad += 1
        plan["overlap"].append({"older": sname, "newer": tgt + " (live rows)", "compared_hours": chk, "bad_hours": bad})
        if chk and bad / chk > opts.get("overlap_bad_fraction", 0.1):
            refuse("OVERLAP_DISAGREES", f"{tgt} live rows and {sname} disagree in {bad} of {chk} hours (not the same counter?)")
    else:
        plan["rows"] = series
        live_after = [r for r in t_sorted if r["start"] > series[-1]["start"]]
        if live_after:
            plan["bridge"] = {"needed": True, "live_first": live_after[0]["start"]}
            warnings.append({"code": "LIVE_ROWS", "detail": f"the target has its own rows from {iso_utc(live_after[0]['start'])}; `bridge` joins the sums"})
    plan["present"] = present
    plan["to_write"] = to_write
    plan["overwrite"] = overwrite
    if reasons:
        plan["status"] = "REFUSED"
        return plan
    plan["status"] = "NOOP" if not to_write else "OK"
    plan["digest"] = digest_of({"target": tgt, "meta": plan["meta"], "rows": [[r["start"], round(r["sum"], 9), round(r["state"], 9)] for r in plan["rows"]]})
    return plan


def plan_bridge(plan_rows: list[dict], live_hourly: list[dict], live_short: list[dict], unit: str | None) -> dict:
    """The adjustment that makes the first live row continue the imported series. Pure.
    plan_rows: the imported rows as stored (last one used); live_*: target rows AFTER the last imported hour (hourly long-term, then 5 minute)."""
    if not plan_rows:
        return {"status": "REFUSED", "reasons": [{"code": "NO_IMPORTED_ROWS", "detail": "nothing imported to join"}]}
    last = plan_rows[-1]
    end = last["start"] + HOUR_MS
    cands = [dict(r, _kind="hour") for r in live_hourly if r["start"] >= end and r.get("sum") is not None and r.get("state") is not None]
    cands += [dict(r, _kind="5minute") for r in live_short if r["start"] >= end and r.get("sum") is not None and r.get("state") is not None]
    if not cands:
        return {"status": "NOOP", "reasons": [{"code": "NO_LIVE_ROWS", "detail": "the target has no live rows after the imported hours yet"}]}
    first = min(cands, key=lambda r: (r["start"], r["_kind"] != "5minute"))      # the earliest row; a 5 minute row first on a tie (it ends sooner)
    kind = first["_kind"]
    if first["state"] < last["state"] - 1e-7:
        return {"status": "REFUSED", "reasons": [{"code": "BRIDGE_ACROSS_RESET", "detail": f"the counter fell from {last['state']:.6g} to {first['state']:.6g}; a reset cannot be bridged automatically"}]}
    wanted = last["sum"] + (first["state"] - last["state"])
    # the live row's own sum may already include earlier live increments inside the row's period; the row's state is the counter at its END
    delta = wanted - first["sum"]
    if abs(delta) <= 1e-9 * max(1.0, abs(wanted)):
        return {"status": "NOOP", "delta": 0.0, "first": first["start"], "kind": kind, "reasons": [{"code": "ALREADY_BRIDGED", "detail": ""}]}
    if wanted < last["sum"] - 1e-7:
        return {"status": "REFUSED", "reasons": [{"code": "NEGATIVE_CHANGE", "detail": "the bridge would make the first live change negative"}]}
    return {"status": "OK", "delta": delta, "adjust_from": hour_floor(first["start"]), "first": first["start"], "kind": kind, "wanted_sum": wanted,
            "live_sum": first["sum"], "last_imported": last["start"], "unit": unit}


# ===========================================================================================================
# 4. Energy dashboard: ids and the double counting check
# ===========================================================================================================
def collect_stat_ids(prefs) -> set[str]:
    """Every statistic id the Energy dashboard preferences name (stat_energy_from/to, stat_cost, included_in_stat, ...)."""
    out: set[str] = set()

    def walk(o, key=""):
        if isinstance(o, dict):
            for k, v in o.items():
                if isinstance(v, str) and (k.startswith("stat_") or k == "included_in_stat") and v:
                    out.add(v)
                else:
                    walk(v, k)
        elif isinstance(o, list):
            for v in o:
                walk(v, key)
    walk(prefs)
    return out


def double_count_check(pairs: list[dict], prefs_ids: set[str]) -> tuple[list[dict], list[dict]]:
    """(refusals, warnings). A target and one of its sources both named by the Energy dashboard would be counted twice."""
    refuse, warn = [], []
    for p in pairs:
        t = p["target"]
        srcs = [s["source"] for s in p["segments"]]
        both = [s for s in srcs if s in prefs_ids and t in prefs_ids]
        if both:
            refuse.append({"code": "DOUBLE_COUNT_RISK", "detail": f"the Energy dashboard names both {t} and {', '.join(both)}: importing would count the same energy twice"})
        elif t in prefs_ids:
            warn.append({"code": "ENERGY_DASHBOARD_CHANGES", "detail": f"the Energy dashboard uses {t}: its history WILL change by the import (pass --accept-energy-dashboard-change to go on)"})
    return refuse, warn


# ===========================================================================================================
# 5. orchestration (reads -> plans; apply; bridge; verify; rollback)
# ===========================================================================================================
def parse_pairs(args) -> list[dict]:
    pairs = []
    if args.map_file:
        with open(args.map_file, encoding="utf-8") as fh:
            doc = json.load(fh)
        for p in doc.get("pairs", []):
            segs = []
            for s in p["segments"]:
                segs.append({"source": s["source"], "from_ms": parse_iso_ms(s["from"]) if s.get("from") else None,
                             "to_ms": None if s.get("to") in (None, "auto") else parse_iso_ms(s["to"]), "auto_to": s.get("to") == "auto",
                             "state_mode": s.get("state_mode")})
            pairs.append({"target": p["target"], "segments": segs})
    if args.preset == "ecco-energy":
        pre = (args.device_prefix + "_") if args.device_prefix else ""
        for tgt, raw in PRESET_ECCO_ENERGY:
            pairs.append({"target": tgt, "segments": [{"source": "sensor." + pre + raw, "from_ms": None, "to_ms": None, "state_mode": "copy"}]})
    for spec in args.pair or []:
        if "=" not in spec:
            raise ValueError(f"--pair needs TARGET=SOURCE, got {spec!r}")
        t, s = spec.split("=", 1)
        pairs.append({"target": t, "segments": [{"source": s, "from_ms": None, "to_ms": None, "state_mode": "copy"}]})
    if not pairs:
        raise ValueError("no pairs: give --preset ecco-energy, --pair TARGET=SOURCE or --map-file")
    seen = set()
    for p in pairs:
        ids = [p["target"]] + [s["source"] for s in p["segments"]]
        if not all(ID_RE.match(i) for i in ids):
            raise ValueError(f"not a statistic id: {ids}")
        if p["target"] in seen or p["target"] in [s["source"] for s in p["segments"]]:
            raise ValueError(f"target {p['target']} is listed twice or is its own source")
        seen.add(p["target"])
    return pairs


def preflight(ha: Ha, require_running: bool = True) -> dict:
    cfg = ha.config()
    info = ha.recorder_info()
    if require_running and cfg.get("state") != "RUNNING":
        raise Refused("HA_NOT_RUNNING", f"state is {cfg.get('state')}")
    if info.get("migration_in_progress") or not info.get("recording", True) or not info.get("thread_running", True):
        raise Refused("RECORDER_NOT_READY", f"migration_in_progress={info.get('migration_in_progress')} recording={info.get('recording')} thread_running={info.get('thread_running')}")
    return {"version": cfg.get("version"), "time_zone": cfg.get("time_zone"), "state": cfg.get("state"), "backlog": info.get("backlog")}


def auto_cut(ha: Ha, pair: dict) -> None:
    """Resolve `to: auto` of an older segment: the start of the first complete LOCAL day of the next source (read through period=day, so no time zone maths here)."""
    for k, sg in enumerate(pair["segments"][:-1]):
        if sg.get("auto_to") and sg.get("to_ms") is None:
            nxt = pair["segments"][k + 1]
            hours = ha.rows(nxt["source"], 0, None, "hour", ("sum",))
            days = ha.rows(nxt["source"], 0, None, "day", ("sum",))
            if not hours or not days:
                continue
            first_hour = hours[0]["start"]
            cut = next((d["start"] for d in days if d["start"] >= first_hour), None)
            if cut is not None:
                sg["to_ms"] = cut
                nxt["from_ms"] = cut


def gather(ha: Ha, pairs: list[dict]) -> dict:
    """All reads a plan needs. Returns a bundle {src_meta, dst_meta, src, dst_rows, prefs_ids, snapshot}."""
    for p in pairs:
        auto_cut(ha, p)
    ids = sorted({s["source"] for p in pairs for s in p["segments"]} | {p["target"] for p in pairs})
    meta = ha.metadata(ids)
    src, dst_rows, dst_short = {}, {}, {}
    for p in pairs:
        for s in p["segments"]:
            if s["source"] not in src:
                src[s["source"]] = ha.rows(s["source"], 0, None, "hour", ("state", "sum")) if s["source"] in meta else []
        dst_rows[p["target"]] = ha.rows(p["target"], 0, None, "hour", ("state", "sum")) if p["target"] in meta else []
        dst_short[p["target"]] = ha.rows(p["target"], 0, None, "5minute", ("state", "sum")) if p["target"] in meta else []
    prefs_ids = collect_stat_ids(ha.energy_prefs())
    return {"meta": meta, "src": src, "dst_rows": dst_rows, "dst_short": dst_short, "prefs_ids": prefs_ids}


def plans_for(ha: Ha, pairs: list[dict], opts: dict, now_ms: int):
    g = gather(ha, pairs)
    plans = []
    for p in pairs:
        pl = make_plan(p, src=g["src"], src_meta={k: v for k, v in g["meta"].items()}, dst_meta=g["meta"].get(p["target"]), dst_rows=g["dst_rows"][p["target"]], now_ms=now_ms, opts=opts, dst_short=g["dst_short"][p["target"]])
        plans.append(pl)
    refusals, warns = double_count_check(pairs, g["prefs_ids"])
    # an alias that already exists says which counter it reads (attribute source_entity): the pair must name that counter
    states = ha.states()
    for p, pl in zip(pairs, plans):
        st = states.get(p["target"])
        if st is None:
            continue
        se = (st.get("attributes") or {}).get("source_entity")
        last = p["segments"][-1]["source"]
        if isinstance(se, str) and se != last:
            pl["reasons"].append({"code": "MAPPING_MISMATCH", "detail": f"{p['target']} reads {se}, the pair names {last}"})
            pl["status"] = "REFUSED"
        elif not isinstance(se, str):
            pl["warnings"].append({"code": "MAPPING_NOT_CHECKED", "detail": f"{p['target']} has no source_entity attribute to check the pair against"})
    return plans, refusals, warns, g


def combined_digest(plans: list[dict]) -> str:
    return digest_of([p.get("digest") or p["target"] for p in plans])


def energy_snapshot(ha: Ha, prefs_ids: set[str], now_ms: int, days: int = 60) -> dict:
    snap = {}
    for sid in sorted(prefs_ids):
        try:
            rows = ha.rows(sid, now_ms - days * DAY_MS, now_ms + DAY_MS, "day", ("change",))
        except HaError:
            rows = []
        snap[sid] = [[r["start"], None if r.get("change") is None else round(r["change"], 9)] for r in rows]
    return snap


def commands_sent(ha: Ha) -> dict:
    """What this run sent to Home Assistant, by command type (the audit trail printed with every write)."""
    out: dict = {}
    for c in ha.calls:
        out[c["type"]] = out.get(c["type"], 0) + 1
    return out


def sha256_file(path: str) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def write_json(path: str, obj) -> None:
    with open(path, "w", encoding="ascii", newline="\n") as fh:
        json.dump(obj, fh, indent=1, sort_keys=True)
        fh.write("\n")


def journal(run_dir: str, event: dict) -> None:
    with open(os.path.join(run_dir, "journal.jsonl"), "a", encoding="ascii", newline="\n") as fh:
        fh.write(json.dumps({"t": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), **event}, sort_keys=True) + "\n")


def wait_rows(ha: Ha, sid: str, expected: list[dict], timeout: float, poll: float = 0.25) -> bool:
    """The import command returns before the recorder has written: poll until every expected row is readable and equal."""
    if not expected:
        return True
    lo, hi = expected[0]["start"], expected[-1]["start"] + HOUR_MS
    end = time.monotonic() + timeout
    while True:
        got = {r["start"]: r for r in ha.rows(sid, lo, hi, "hour", ("state", "sum"))}
        if all(r["start"] in got and same(got[r["start"]]["sum"], r["sum"]) and same(got[r["start"]]["state"], r["state"]) for r in expected):
            return True
        if time.monotonic() >= end:
            return False
        time.sleep(poll)


def make_run_dir(backup_dir: str, digest: str) -> str:
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    run = os.path.join(backup_dir, f"run_{stamp}_{digest[:8]}")
    os.makedirs(run, exist_ok=False)
    return run


def apply_plans(ha: Ha, pairs, plans, g, opts, backup_dir: str, now_ms: int, *, hook=None, confirm: str = "", chunk: int = 500, wait_s: float = 60.0, out=None) -> dict:
    digest = combined_digest(plans)
    if confirm != digest:
        raise Refused("DIGEST_MISMATCH", f"--confirm-digest {confirm!r} is not the digest of the plan just computed ({digest}); run `plan` again and review it")
    if not backup_dir:
        raise Refused("NO_BACKUP_DIR", "a write needs --backup-dir")
    bad = [p for p in plans if p["status"] == "REFUSED"]
    if bad:
        raise Refused("PLAN_REFUSED", "; ".join(f"{p['target']}: {r['code']}" for p in bad for r in p["reasons"]))
    if opts.get("refusals"):
        raise Refused(opts["refusals"][0]["code"], opts["refusals"][0]["detail"])
    run = make_run_dir(backup_dir, digest)
    os.makedirs(os.path.join(run, "before"))
    snap_before = energy_snapshot(ha, g["prefs_ids"], now_ms)
    write_json(os.path.join(run, "plan.json"), {"tool": VERSION, "digest": digest, "now": now_ms, "pairs": [{"target": p["target"], "segments": p["segments"], "meta": p["meta"], "range": p.get("range"), "digest": p.get("digest"),
                                                                 "rows": p["rows"], "meta_exists": p["meta_exists"], "bridge": p["bridge"],
                                                                 "write_first": min(r["start"] for r in p["to_write"]) if p["to_write"] else None,
                                                                 "write_last": max(r["start"] for r in p["to_write"]) if p["to_write"] else None} for p in plans]})
    write_json(os.path.join(run, "energy_snapshot_before.json"), snap_before)
    for p in plans:
        full = ha.rows(p["target"], 0, None, "hour", ("state", "sum"))
        write_json(os.path.join(run, "before", p["target"] + ".json"), {"meta": g["meta"].get(p["target"]), "rows": full, "overwrite": [o["existing"] for o in p["overwrite"]]})
    manifest = {"tool": VERSION, "digest": digest, "files": {}}
    for root, _d, files in os.walk(run):
        for f in sorted(files):
            fp = os.path.join(root, f)
            manifest["files"][os.path.relpath(fp, run).replace("\\", "/")] = sha256_file(fp)
    write_json(os.path.join(run, "MANIFEST.json"), manifest)
    for rel, h in manifest["files"].items():                     # read the backup back before the first write
        if sha256_file(os.path.join(run, rel)) != h:
            raise Refused("BACKUP_NOT_VERIFIED", rel)
    journal(run, {"event": "backup_verified", "digest": digest})
    report = {"run_dir": run, "digest": digest, "written": {}, "skipped_present": {}}
    for p in plans:
        tgt = p["target"]
        todo = p["to_write"]
        report["skipped_present"][tgt] = p["present"]
        if not todo:
            report["written"][tgt] = 0
            continue
        journal(run, {"event": "begin", "target": tgt, "rows": len(todo), "meta_created": not p["meta_exists"]})
        n = 0
        for i in range(0, len(todo), chunk):
            part = todo[i:i + chunk]
            if hook:
                hook("before_chunk", tgt, i // chunk)
            try:
                ha.import_rows(p["meta"], part)
            except HaError as exc:
                journal(run, {"event": "interrupted", "target": tgt, "chunk": i // chunk, "why": str(exc)[:120]})
                raise Interrupted(f"{tgt}: connection lost before chunk {i // chunk} was confirmed; run the same command again to resume ({exc})") from None
            try:
                ok = wait_rows(ha, tgt, part, wait_s)
            except HaError as exc:
                journal(run, {"event": "interrupted", "target": tgt, "chunk": i // chunk, "why": str(exc)[:120]})
                raise Interrupted(f"{tgt}: connection lost while waiting for chunk {i // chunk}; run the same command again to resume ({exc})") from None
            if not ok:
                journal(run, {"event": "unconfirmed", "target": tgt, "chunk": i // chunk})
                raise Interrupted(f"{tgt}: chunk {i // chunk} was not readable within {wait_s:.0f} s; nothing further written; check the recorder, then run the same command again")
            n += len(part)
            journal(run, {"event": "chunk_ok", "target": tgt, "chunk": i // chunk, "rows": len(part)})
        report["written"][tgt] = n
        journal(run, {"event": "done", "target": tgt, "rows": n})
    report["energy_snapshot_equal"] = (energy_snapshot(ha, g["prefs_ids"], now_ms) == snap_before)
    if not report["energy_snapshot_equal"]:
        journal(run, {"event": "energy_snapshot_changed"})
    report["commands_sent"] = commands_sent(ha)
    return report


def verify_plans(ha: Ha, plans: list[dict], now_ms: int, g: dict, run_dir: str | None = None) -> dict:
    """Read-only. For each pair: the planned rows are all present and equal; the day and month totals of the imported range equal the source's."""
    res = {"pairs": {}, "ok": True}
    for p in plans:
        tgt = p["target"]
        rows = {r["start"]: r for r in ha.rows(tgt, 0, None, "hour", ("state", "sum"))}
        miss = [r["start"] for r in p["rows"] if r["start"] not in rows]
        diff = [r["start"] for r in p["rows"] if r["start"] in rows and not (same(rows[r["start"]]["sum"], r["sum"]) and same(rows[r["start"]]["state"], r["state"]))]
        entry = {"planned": len(p["rows"]), "missing": len(miss), "different": len(diff), "state": "complete" if not miss and not diff else "partial" if len(miss) < len(p["rows"]) else "none"}
        # conservation per local day and month over the days wholly inside the imported range (HA does the time zone work)
        if p["rows"] and not miss and not diff and p.get("segments"):
            last_seg = p["segments"][-1]["source"]
            first, last = p["rows"][0]["start"], p["rows"][-1]["start"] + HOUR_MS
            comp = {}
            for period in ("day", "month"):
                a = ha.rows(tgt, first, last, period, ("change",))
                b = ha.rows(last_seg, first, last, period, ("change",))
                bm = {r["start"]: r for r in b}
                inside = [r for r in a if r["start"] > first and r["end"] <= last and r["start"] in bm]
                worst = 0.0
                for r in inside:
                    if r.get("change") is not None and bm[r["start"]].get("change") is not None:
                        worst = max(worst, abs(r["change"] - bm[r["start"]]["change"]))
                comp[period] = {"compared": len(inside), "worst_abs_diff": worst}
            entry["conservation"] = comp
            if len(p["segments"]) == 1 and any(c["worst_abs_diff"] > 1e-6 for c in comp.values()):
                entry["state"] = "conservation_failed"
        res["pairs"][tgt] = entry
        if entry["state"] not in ("complete",):
            res["ok"] = False
    if run_dir and os.path.exists(os.path.join(run_dir, "energy_snapshot_before.json")):
        with open(os.path.join(run_dir, "energy_snapshot_before.json"), encoding="ascii") as fh:
            before = json.load(fh)
        now = energy_snapshot(ha, set(before), now_ms)
        res["energy_dashboard_unchanged"] = (now == before)
        if not res["energy_dashboard_unchanged"]:
            res["ok"] = False
    return res


def bridge_pairs(ha: Ha, run_dir: str, now_ms: int, *, apply: bool, confirm: str = "", wait_s: float = 60.0) -> dict:
    with open(os.path.join(run_dir, "plan.json"), encoding="ascii") as fh:
        saved = json.load(fh)
    plans = []
    for p in saved["pairs"]:
        tgt = p["target"]
        meta = ha.metadata([tgt]).get(tgt)
        unit = meta.get("statistics_unit_of_measurement") if meta else None
        have = {r["start"]: r for r in ha.rows(tgt, 0, None, "hour", ("state", "sum"))}
        ours = [r for r in p["rows"] if r["start"] in have and same(have[r["start"]]["sum"], r["sum"]) and same(have[r["start"]]["state"], r["state"])]
        if len(ours) != len(p["rows"]):
            plans.append({"target": tgt, "status": "REFUSED", "reasons": [{"code": "IMPORT_INCOMPLETE", "detail": f"{len(ours)} of {len(p['rows'])} imported rows are present and equal"}]})
            continue
        last = p["rows"][-1]["start"] + HOUR_MS
        live_h = ha.rows(tgt, last, None, "hour", ("state", "sum"))
        live_s = ha.rows(tgt, last, None, "5minute", ("state", "sum"))
        b = plan_bridge(p["rows"], live_h, live_s, unit)
        b["target"] = tgt
        plans.append(b)
    dig = digest_of([[b["target"], b["status"], round(b.get("delta", 0.0), 6), b.get("adjust_from")] for b in plans])
    out = {"plans": plans, "digest": dig, "applied": {}}
    if not apply:
        return out
    if confirm != dig:
        raise Refused("DIGEST_MISMATCH", f"--confirm-digest does not match the bridge plan digest {dig}")
    if any(b["status"] == "REFUSED" for b in plans):
        raise Refused("BRIDGE_REFUSED", "; ".join(f"{b['target']}: {r['code']}" for b in plans for r in b.get("reasons", [])))
    for b in plans:
        if b["status"] != "OK":
            continue
        journal(run_dir, {"event": "bridge_begin", "target": b["target"], "delta": b["delta"], "adjust_from": b["adjust_from"]})
        ha.adjust(b["target"], b["adjust_from"], b["delta"], b["unit"])
        end = time.monotonic() + wait_s
        while True:
            rows = ha.rows(b["target"], b["first"], b["first"] + HOUR_MS, "5minute" if b["kind"] == "5minute" else "hour", ("state", "sum"))
            if rows and same(rows[0]["sum"], b["wanted_sum"], 1e-7):
                break
            if time.monotonic() >= end:
                journal(run_dir, {"event": "bridge_unconfirmed", "target": b["target"]})
                raise Interrupted(f"{b['target']}: the adjustment was not visible within {wait_s:.0f} s; do NOT repeat it blindly: run `bridge` again (it recomputes the need and is idempotent)")
            time.sleep(0.25)
        journal(run_dir, {"event": "bridge_done", "target": b["target"], "delta": b["delta"], "adjust_from": b["adjust_from"], "first": b["first"], "kind": b["kind"], "live_sum": b["live_sum"]})
        out["applied"][b["target"]] = b["delta"]
    return out


def rollback_run(ha: Ha, run_dir: str, now_ms: int, *, wait_s: float = 60.0) -> dict:
    """Undo: reverse bridges (newest first), clear exactly the imported hour range, restore overwritten rows, drop metadata we created if nothing is left."""
    with open(os.path.join(run_dir, "plan.json"), encoding="ascii") as fh:
        saved = json.load(fh)
    events = []
    jp = os.path.join(run_dir, "journal.jsonl")
    if os.path.exists(jp):
        with open(jp, encoding="ascii") as fh:
            events = [json.loads(x) for x in fh if x.strip()]
    report = {"targets": {}}
    for p in saved["pairs"]:
        tgt = p["target"]
        with open(os.path.join(run_dir, "before", tgt + ".json"), encoding="ascii") as fh:
            before = json.load(fh)
        entry = {"bridge_undone": 0.0, "cleared": False, "restored": 0, "metadata_dropped": False}
        bridged = [e for e in events if e.get("target") == tgt and e.get("event") == "bridge_done"]
        undone = [e for e in events if e.get("target") == tgt and e.get("event") == "bridge_undone"]
        for e in reversed(bridged[:len(bridged) - len(undone)] if undone else bridged):
            unit = (ha.metadata([tgt]).get(tgt) or {}).get("statistics_unit_of_measurement")
            ha.adjust(tgt, e["adjust_from"], -e["delta"], unit)
            end = time.monotonic() + wait_s
            while True:
                rows = ha.rows(tgt, e["first"], e["first"] + HOUR_MS, "5minute" if e["kind"] == "5minute" else "hour", ("sum",))
                if rows and same(rows[0]["sum"], e["live_sum"], 1e-7):
                    break
                if time.monotonic() >= end:
                    raise Interrupted(f"{tgt}: the reversal of the bridge was not visible within {wait_s:.0f} s; run rollback again")
                time.sleep(0.25)
            entry["bridge_undone"] += e["delta"]
            journal(run_dir, {"event": "bridge_undone", "target": tgt, "delta": e["delta"], "adjust_from": e["adjust_from"]})
        if p.get("write_first") is not None:                 # only what THIS run was to write (a NOOP run, or the second run of a resume, undoes just its own part)
            first, last = p["write_first"], p["write_last"] + HOUR_MS
            now_rows = [r for r in ha.rows(tgt, first, last, "hour", ("state", "sum"))]
            planned = {r["start"]: r for r in p["rows"]}
            prior = {r["start"]: r for r in before["rows"]}
            foreign = [r["start"] for r in now_rows if r["start"] not in planned or not (same(planned[r["start"]]["sum"], r["sum"]) and same(planned[r["start"]]["state"], r["state"]))
                       if r["start"] not in prior]
            if foreign:
                raise Refused("TARGET_CHANGED_SINCE_IMPORT", f"{len(foreign)} rows in the imported range are neither the import nor the backup (first: {iso_utc(foreign[0])}); look before clearing")
            ha.clear_range(tgt, first, last)
            entry["cleared"] = True
            journal(run_dir, {"event": "range_cleared", "target": tgt, "first": first, "last": last})
        restore = [r for r in before["rows"] if p.get("write_first") is not None and p["write_first"] <= r["start"] <= p["write_last"]]
        if restore:
            meta = {"has_mean": False, "mean_type": 0, "has_sum": True, "name": None, "source": "recorder", "statistic_id": tgt, "unit_class": "energy",
                    "unit_of_measurement": (before.get("meta") or {}).get("statistics_unit_of_measurement") or p["meta"]["unit_of_measurement"]}
            ha.import_rows(meta, restore)
            if not wait_rows(ha, tgt, restore, wait_s):
                raise Interrupted(f"{tgt}: restored rows were not readable within {wait_s:.0f} s")
            entry["restored"] = len(restore)
            journal(run_dir, {"event": "restored", "target": tgt, "rows": len(restore)})
        if p.get("write_first") is not None and not p.get("meta_exists") and not before["rows"]:
            left = ha.rows(tgt, 0, None, "hour", ("sum",)) + ha.rows(tgt, 0, None, "5minute", ("sum",))
            if not left:
                ha.clear_all(tgt)
                entry["metadata_dropped"] = True
                journal(run_dir, {"event": "metadata_dropped", "target": tgt})
        report["targets"][tgt] = entry
    return report


# ===========================================================================================================
# 6. command line
# ===========================================================================================================
def read_token(args, environ) -> str:
    if args.token_file:
        with open(args.token_file, encoding="utf-8") as fh:
            tok = fh.read().strip()
    else:
        tok = environ.get("SUPERVISOR_TOKEN", "")
    if not tok:
        raise ValueError("no token: give --token-file or set SUPERVISOR_TOKEN")
    return tok


def build_parser() -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(prog="ha_stats", description=__doc__.split("\n")[0])
    ap.add_argument("command", choices=["inventory", "plan", "apply", "bridge", "verify", "rollback"])
    ap.add_argument("--url", default="http://127.0.0.1:8123")
    ap.add_argument("--token-file")
    ap.add_argument("--allow-host", action="append", default=[])
    ap.add_argument("--preset", choices=["ecco-energy"])
    ap.add_argument("--device-prefix", default="", help="the site's device prefix of the dongle ids (the part before _ecco_clock_dongle)")
    ap.add_argument("--pair", action="append", help="TARGET=SOURCE (one source)")
    ap.add_argument("--map-file", help="JSON with pairs and segments (see example_map.json)")
    ap.add_argument("--since")
    ap.add_argument("--until")
    ap.add_argument("--now", help="ISO time with zone (tests); default: the PC clock")
    ap.add_argument("--max-gap-hours", type=int, default=24)
    ap.add_argument("--allow-gaps", action="store_true")
    ap.add_argument("--overwrite", action="store_true", help="replace target rows that differ from the plan (they are backed up first)")
    ap.add_argument("--accept-energy-dashboard-change", action="store_true")
    ap.add_argument("--backup-dir")
    ap.add_argument("--run-dir")
    ap.add_argument("--confirm-digest", default="")
    ap.add_argument("--yes-write", action="store_true")
    ap.add_argument("--chunk", type=int, default=500)
    ap.add_argument("--wait-s", type=float, default=60.0)
    ap.add_argument("--json", action="store_true")
    return ap


def emit(out, obj, as_json: bool, text_fn=None) -> None:
    if as_json or text_fn is None:
        out.write(json.dumps(obj, indent=1, sort_keys=True) + "\n")
    else:
        out.write(text_fn(obj) + "\n")


def plan_text(plans, refusals, warns, digest, pre) -> str:
    lines = [f"ha_stats {VERSION}: home assistant {pre.get('version')} time zone {pre.get('time_zone')}  (DRY RUN: nothing was written)"]
    for p in plans:
        r = p.get("range") or {}
        span = f"{iso_utc(r['first'])[:16]} .. {iso_utc(r['last'])[:16]}" if r.get("rows") else "-"
        lines.append(f"  {p['target']}: {p['status']}  rows {r.get('rows', 0)}  to write {len(p['to_write'])}  present {p['present']}  range {span}  bridge {'needed' if p['bridge'].get('needed') else 'not needed'}")
        for x in p["reasons"]:
            lines.append(f"      REFUSED {x['code']}: {x['detail']}")
        for x in p["warnings"]:
            lines.append(f"      note {x['code']}: {x['detail']}")
    for x in refusals:
        lines.append(f"  REFUSED {x['code']}: {x['detail']}")
    for x in warns:
        lines.append(f"  note {x['code']}: {x['detail']}")
    lines.append(f"  plan digest: {digest}")
    if plans and plans[0].get("until") is not None:
        lines.append(f"  the range ends before {iso_utc(plans[0]['until'])}: give apply the same limit (--until {iso_utc(plans[0]['until'])}) or its digest changes when the next hour completes")
    return "\n".join(lines)


def main(argv=None, environ=None, out=None, err=None, transport_factory=None, hook=None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    environ = os.environ if environ is None else environ
    out = out or sys.stdout
    err = err or sys.stderr
    try:
        args = build_parser().parse_args(argv)
    except SystemExit as exc:
        return 2 if exc.code else 0
    try:
        now_ms = parse_iso_ms(args.now) if args.now else int(time.time() * 1000)
        opts = {"unit": "kWh", "max_gap_hours": args.max_gap_hours, "allow_gaps": args.allow_gaps, "overwrite": args.overwrite,
                "since_ms": parse_iso_ms(args.since) if args.since else None, "until_ms": parse_iso_ms(args.until) if args.until else None}
        for k in ("since_ms", "until_ms"):
            if opts[k] is not None and opts[k] % HOUR_MS:
                raise ValueError("--since and --until must be on the hour")
        write_cmd = args.command in ("apply", "bridge", "rollback") and args.yes_write
        if transport_factory is not None:
            transport = transport_factory()
        else:
            hosts = tuple(DEFAULT_ALLOWED_HOSTS) + tuple(args.allow_host)
            transport = WsTransport(args.url, read_token(args, environ), hosts).connect()
        ha = Ha(transport, allow_write=write_cmd)
        try:
            pre = preflight(ha, require_running=True)
            if args.command in ("rollback",):
                if not args.run_dir:
                    raise ValueError("rollback needs --run-dir")
                if not args.yes_write:
                    err.write("rollback is a write: add --yes-write (this was a dry description only)\n")
                    return 1
                rb = rollback_run(ha, args.run_dir, now_ms, wait_s=args.wait_s)
                rb["commands_sent"] = commands_sent(ha)
                emit(out, rb, args.json)
                return 0
            if args.command == "bridge":
                if not args.run_dir:
                    raise ValueError("bridge needs --run-dir")
                res = bridge_pairs(ha, args.run_dir, now_ms, apply=write_cmd, confirm=args.confirm_digest, wait_s=args.wait_s)
                res["commands_sent"] = commands_sent(ha)
                emit(out, res, args.json)
                return 1 if any(b["status"] == "REFUSED" for b in res["plans"]) else 0
            pairs = parse_pairs(args)
            plans, refusals, warns, g = plans_for(ha, pairs, opts, now_ms)
            if warns and not args.accept_energy_dashboard_change:
                refusals = refusals + [w for w in warns if w["code"] == "ENERGY_DASHBOARD_CHANGES" and args.command == "apply"]
            digest = combined_digest(plans)
            if args.command == "inventory":
                inv = {"pre": pre, "ids": {k: {"unit": v.get("statistics_unit_of_measurement"), "has_sum": v.get("has_sum"), "has_mean": v.get("has_mean")} for k, v in g["meta"].items()},
                       "source_rows": {k: {"rows": len(v), "first": iso_utc(v[0]["start"]) if v else None, "last": iso_utc(v[-1]["start"]) if v else None, "gaps": len(gaps_of(v))} for k, v in g["src"].items()},
                       "target_rows": {k: {"rows": len(v), "first": iso_utc(v[0]["start"]) if v else None, "last": iso_utc(v[-1]["start"]) if v else None} for k, v in g["dst_rows"].items()},
                       "energy_dashboard_ids": sorted(g["prefs_ids"])}
                emit(out, inv, True)
                return 0
            if args.command == "plan":
                if args.json:
                    emit(out, {"pre": pre, "plans": [{k: v for k, v in p.items() if k not in ("rows", "to_write")} | {"rows_planned": len(p["rows"]), "rows_to_write": len(p["to_write"])} for p in plans],
                               "refusals": refusals, "warnings": warns, "digest": digest}, True)
                else:
                    out.write(plan_text(plans, refusals, warns, digest, pre) + "\n")
                return 1 if refusals or any(p["status"] == "REFUSED" for p in plans) else 0
            if args.command == "apply":
                if not args.yes_write:
                    err.write("apply is a write: add --yes-write --confirm-digest <digest from plan> --backup-dir DIR\n")
                    return 1
                opts2 = dict(opts)
                opts2["refusals"] = refusals
                rep = apply_plans(ha, pairs, plans, g, opts2, args.backup_dir or "", now_ms, hook=hook, confirm=args.confirm_digest, chunk=args.chunk, wait_s=args.wait_s)
                emit(out, rep, args.json)
                return 0
            if args.command == "verify":
                # verify against the plan recomputed from the SAME sources (idempotent): everything present means a NOOP plan with all rows present
                res = verify_plans(ha, plans, now_ms, g, args.run_dir)
                emit(out, res, True)
                return 0 if res["ok"] else 4
        finally:
            transport.close()
    except Refused as exc:
        err.write(f"REFUSED {exc.code}: {exc.detail}\n")
        return 1
    except Interrupted as exc:
        err.write(f"INTERRUPTED: {exc}\n")
        return 5
    except HaError as exc:
        err.write(f"HOME ASSISTANT ERROR: {exc}\n")
        return 3
    except (ValueError, OSError, KeyError) as exc:
        err.write(f"BAD ARGUMENTS: {type(exc).__name__}: {exc}\n")
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
