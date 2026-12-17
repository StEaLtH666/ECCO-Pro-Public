#!/usr/bin/env python3
"""READ-ONLY generic Home Assistant history exporter (raw state history or long-term / short-term statistics), offline data tooling.

This file lives in the repository's root tools/ directory, OUTSIDE the intelligence package: the Intelligence decision engine never imports
or runs it (tools/tests/test_ha_history_export.py enforces that and scans this file with its own safety rules). It only feeds the offline
analysis tools: intelligence/tools/history_convert.py reads its JSON output.

Run it ON the Home Assistant host (the SSH add-on), feeding the script on stdin and the request as ONE base64 JSON argument:

    python3 -I - <base64-request> < tools/ha_history_export.py > out.json

It talks only to the Supervisor proxy (default http://supervisor/core) with the bearer token from the SUPERVISOR_TOKEN environment
variable. The token is read once, only ever placed in the Authorization header / the websocket auth message, and is never printed,
logged or written. It sends HTTP GET requests only:

  * mode "history": GET /api/history/period/<start>?filter_entity_id=<one entity>&end_time=...&minimal_response&no_attributes
    &significant_changes_only=0, one entity and one window at a time. Raw states are kept by the recorder for about 10 days.
  * mode "statistics": Home Assistant has no REST route for its statistics, so this uses the websocket (the connection is an HTTP GET
    upgrade) and sends exactly two messages: the auth message and ONE read-only query, `recorder/statistics_during_period`. Hourly
    long-term statistics (mean / min / max / state / sum) are kept indefinitely; 5-minute short-term statistics for about 10 days.
No service call, no state write, no other websocket command exists in this file (a test enforces it).

Request (before base64): {"mode": "history" | "statistics", "entities": ["<entity or statistic id>", ...], "start": "<aware ISO>",
"end": "<aware ISO>", "period": "5minute" | "hour" (statistics only, default "hour"), "chunk_hours": 24 (history only),
"base": "http://supervisor/core" (optional; only supervisor, localhost and 127.0.0.1 over http are accepted)}.
Entity ids come from the site's git-ignored profile (see history_convert.make_request), never from this repository.

Output (stdout, JSON): {"format": "ecco-ha-history/1", "mode": ..., "start": ..., "end": ..., "period": ..., "entities": {id: rows}} where rows are
history: [[<utc epoch seconds>, "<state string, e.g. '123.4' or 'unavailable'>"], ...] (a state holds until the next row), or
statistics: [[<bucket start, utc epoch seconds>, mean, min, max, state, sum], ...] (null where a field is absent).
Exit codes: 0 ok, 2 bad request, 3 request failed, 42 no SUPERVISOR_TOKEN. Stdlib only (runs unchanged on the add-on's python3)."""

from __future__ import annotations

import base64
import hashlib
import json
import os
import re
import socket
import struct
import sys
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timedelta, timezone

FORMAT = "ecco-ha-history/1"
DEFAULT_BASE = "http://supervisor/core"
ALLOWED_HOSTS = ("supervisor", "localhost", "127.0.0.1")
MAX_ENTITIES = 40
MAX_DAYS = {"history": 40, "statistics": 800}
ID_RE = re.compile(r"^[a-z0-9_]+\.[a-z0-9_]+$|^[a-z0-9_]+:[a-z0-9_.]+$")
WS_GUID = "258EAFA5-E914-47DA-95CA-C5AB0DC85B11"
STAT_TYPES = ("mean", "min", "max", "state", "sum")


class BadRequest(ValueError):
    pass


class RequestFailed(RuntimeError):
    pass


def _parse_time(v) -> datetime:
    try:
        dt = datetime.fromisoformat(str(v).replace("Z", "+00:00"))
    except ValueError as exc:
        raise BadRequest(f"time {v!r} is not ISO 8601") from exc
    if dt.tzinfo is None:
        raise BadRequest(f"time {v!r} has no time zone")
    return dt.astimezone(timezone.utc)


def decode_request(b64: str) -> dict:
    """Validate the request; raises BadRequest. Returns normalised fields (aware UTC datetimes)."""
    try:
        req = json.loads(base64.b64decode(b64.encode("ascii"), validate=True).decode("utf-8"))
    except (ValueError, UnicodeError) as exc:
        raise BadRequest("the argument is not base64 JSON") from exc
    if not isinstance(req, dict):
        raise BadRequest("the request must be a JSON object")
    mode = req.get("mode")
    if mode not in ("history", "statistics"):
        raise BadRequest("mode must be 'history' or 'statistics'")
    ents = req.get("entities")
    if not isinstance(ents, list) or not ents or len(ents) > MAX_ENTITIES or len(set(ents)) != len(ents) or not all(isinstance(e, str) and ID_RE.match(e) for e in ents):
        raise BadRequest(f"entities must be 1-{MAX_ENTITIES} distinct entity / statistic ids")
    start, end = _parse_time(req.get("start")), _parse_time(req.get("end"))
    if end <= start:
        raise BadRequest("end must be after start")
    if end - start > timedelta(days=MAX_DAYS[mode]):
        raise BadRequest(f"a {mode} request may span at most {MAX_DAYS[mode]} days")
    period = req.get("period", "hour")
    if mode == "statistics" and period not in ("5minute", "hour"):
        raise BadRequest("period must be '5minute' or 'hour'")
    chunk = req.get("chunk_hours", 24)
    if not isinstance(chunk, int) or isinstance(chunk, bool) or not 1 <= chunk <= 168:
        raise BadRequest("chunk_hours must be 1-168")
    base = req.get("base", DEFAULT_BASE)
    u = urllib.parse.urlparse(base)
    if u.scheme != "http" or u.hostname not in ALLOWED_HOSTS or "@" in u.netloc or u.username or u.query or u.fragment:
        raise BadRequest("base must be http://supervisor/core (or loopback for tests)")
    return {"mode": mode, "entities": list(ents), "start": start, "end": end, "period": period, "chunk_hours": chunk, "base": base.rstrip("/")}


# ---------------------------------------------------------------------------------------------------- raw history (GET)
def _get_json(url: str, token: str, timeout: float = 60.0):
    req = urllib.request.Request(url, method="GET", headers={"Authorization": "Bearer " + token, "Accept": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:      # noqa: S310  (http to the supervisor proxy only)
            return json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        raise RequestFailed(f"HTTP {exc.code}") from None
    except (urllib.error.URLError, OSError, ValueError) as exc:
        raise RequestFailed(type(exc).__name__) from None


def _epoch(iso: str) -> float:
    return _parse_time(iso).timestamp()


def fetch_history(req: dict, token: str) -> dict[str, list]:
    out: dict[str, list] = {}
    step = timedelta(hours=req["chunk_hours"])
    for ent in req["entities"]:
        seen: dict[tuple, None] = {}
        t0 = req["start"]
        while t0 < req["end"]:
            t1 = min(req["end"], t0 + step)
            url = (f"{req['base']}/api/history/period/{urllib.parse.quote(t0.isoformat(), safe='')}?filter_entity_id={urllib.parse.quote(ent, safe='')}"
                   f"&end_time={urllib.parse.quote(t1.isoformat(), safe='')}&minimal_response&no_attributes&significant_changes_only=0")
            try:
                data = _get_json(url, token)
            except RequestFailed as exc:
                raise RequestFailed(f"{ent}: {exc}") from None
            for series in data if isinstance(data, list) else ():
                for row in series:
                    if not isinstance(row, dict) or "state" not in row:
                        continue
                    stamp = row.get("last_changed") or row.get("last_updated")
                    if stamp is None:
                        continue
                    seen[(round(_epoch(stamp), 3), str(row["state"]))] = None
            t0 = t1
        out[ent] = [[t, s] for t, s in sorted(seen, key=lambda k: k[0])]
    return out


# ---------------------------------------------------------------------------------------------------- statistics (websocket, one read-only query)
def _ws_send(sock: socket.socket, obj: dict) -> None:
    payload = json.dumps(obj).encode("utf-8")
    mask = os.urandom(4)
    n = len(payload)
    head = bytes([0x81]) + (bytes([0x80 | n]) if n < 126 else bytes([0x80 | 126]) + struct.pack(">H", n) if n < 65536 else bytes([0x80 | 127]) + struct.pack(">Q", n))
    sock.sendall(head + mask + bytes(b ^ mask[i % 4] for i, b in enumerate(payload)))


class _Buf:
    """The socket plus any bytes that arrived in the same segment as the handshake reply (Home Assistant sends auth_required at once)."""

    def __init__(self, sock: socket.socket, pending: bytes = b""):
        self.sock = sock
        self.buf = pending

    def exact(self, n: int) -> bytes:
        while len(self.buf) < n:
            chunk = self.sock.recv(max(4096, n - len(self.buf)))
            if not chunk:
                raise RequestFailed("connection closed")
            self.buf += chunk
        out, self.buf = self.buf[:n], self.buf[n:]
        return out


def _ws_recv(conn: _Buf) -> dict:
    msg = b""
    while True:
        b0, b1 = conn.exact(2)
        op, n = b0 & 0x0F, b1 & 0x7F
        if n == 126:
            n = struct.unpack(">H", conn.exact(2))[0]
        elif n == 127:
            n = struct.unpack(">Q", conn.exact(8))[0]
        data = conn.exact(n)
        if op == 8:
            raise RequestFailed("connection closed")
        if op == 9:                                   # ping: pong with the same payload (masked, as a client must)
            mask = os.urandom(4)
            conn.sock.sendall(bytes([0x8A, 0x80 | len(data)]) + mask + bytes(b ^ mask[i % 4] for i, b in enumerate(data)))
            continue
        if op in (0, 1):
            msg += data
            if b0 & 0x80:
                return json.loads(msg.decode("utf-8"))


def _stat_start(v) -> float | None:
    if isinstance(v, (int, float)) and not isinstance(v, bool):
        return v / 1000.0 if v > 1e11 else float(v)          # newer Home Assistant sends epoch milliseconds
    if isinstance(v, str):
        try:
            return _epoch(v)
        except BadRequest:
            return None
    return None


def fetch_statistics(req: dict, token: str, timeout: float = 120.0) -> dict[str, list]:
    u = urllib.parse.urlparse(req["base"])
    port = u.port or 80
    key = base64.b64encode(os.urandom(16)).decode("ascii")
    try:
        sock = socket.create_connection((u.hostname, port), timeout=timeout)
    except OSError as exc:
        raise RequestFailed(type(exc).__name__) from None
    try:
        sock.sendall((f"GET {u.path}/websocket HTTP/1.1\r\nHost: {u.hostname}:{port}\r\nUpgrade: websocket\r\nConnection: Upgrade\r\n"
                      f"Sec-WebSocket-Key: {key}\r\nSec-WebSocket-Version: 13\r\n\r\n").encode("ascii"))
        buf = b""
        while b"\r\n\r\n" not in buf:
            chunk = sock.recv(4096)
            if not chunk:
                raise RequestFailed("handshake closed")
            buf += chunk
        head, _, rest = buf.partition(b"\r\n\r\n")
        want = base64.b64encode(hashlib.sha1((key + WS_GUID).encode("ascii")).digest()).decode("ascii")
        if b" 101 " not in head.split(b"\r\n", 1)[0] or want.encode("ascii") not in head:
            raise RequestFailed("websocket handshake refused")
        conn = _Buf(sock, rest)
        if _ws_recv(conn).get("type") != "auth_required":
            raise RequestFailed("unexpected greeting")
        _ws_send(sock, {"type": "auth", "access_token": token})
        if _ws_recv(conn).get("type") != "auth_ok":
            raise RequestFailed("authentication refused")
        out: dict[str, list] = {}
        for i, ent in enumerate(req["entities"], start=1):
            _ws_send(sock, {"id": i, "type": "recorder/statistics_during_period", "start_time": req["start"].isoformat(), "end_time": req["end"].isoformat(),
                            "statistic_ids": [ent], "period": req["period"], "types": list(STAT_TYPES)})
            while True:
                m = _ws_recv(conn)
                if m.get("id") == i and m.get("type") == "result":
                    break
            if not m.get("success"):
                raise RequestFailed(f"{ent}: query refused")
            rows = []
            for r in (m.get("result") or {}).get(ent, []):
                t = _stat_start(r.get("start"))
                if t is not None:
                    rows.append([t] + [r.get(k) for k in STAT_TYPES])
            out[ent] = sorted(rows, key=lambda x: x[0])
        return out
    finally:
        sock.close()


# ---------------------------------------------------------------------------------------------------- entry point
def export(req: dict, token: str) -> dict:
    ents = fetch_history(req, token) if req["mode"] == "history" else fetch_statistics(req, token)
    return {"format": FORMAT, "mode": req["mode"], "start": req["start"].isoformat(), "end": req["end"].isoformat(),
            "period": req["period"] if req["mode"] == "statistics" else None, "entities": ents}


def main(argv: list[str] | None = None, environ=None, out=None, err=None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    environ = os.environ if environ is None else environ
    out = out or sys.stdout
    err = err or sys.stderr
    if len(argv) != 1:
        print("usage: python3 -I - <base64-request> < ha_history_export.py > out.json", file=err)
        return 2
    try:
        req = decode_request(argv[0])
    except BadRequest as exc:
        print(f"ha_history_export: bad request: {exc}", file=err)
        return 2
    token = environ.get("SUPERVISOR_TOKEN")
    if not token:
        print("__ECCO_NO_SUPERVISOR_TOKEN__", file=err)
        return 42
    try:
        res = export(req, token)
    except RequestFailed as exc:
        print(f"ha_history_export: request failed: {exc}", file=err)
        return 3
    json.dump(res, out, separators=(",", ":"))
    out.write("\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
