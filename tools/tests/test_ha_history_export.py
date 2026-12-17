#!/usr/bin/env python3
"""Generic read-only Home Assistant history exporter (tools/ha_history_export.py), against a fake Supervisor proxy on loopback.

The exporter is OFFLINE DATA TOOLING. It lives in the repository's root tools/ directory, outside the protected Intelligence package
(intelligence/*.py and intelligence/tools/*.py are scanned by intelligence/tests/test_intelligence_arithmetic.py, which forbids network,
process and supervisor-token vocabulary there). It was moved here from intelligence/tools/ (owner decision, 2026-11-16) with its code unchanged.
The Intelligence scan was not edited and has no exemption for it; the exporter is held to its OWN, stricter rules in [0] and [6]-[10] below.
Why the two arithmetic checks that failed on it now pass, and for the right reason: at 3d4d176 that scan read intelligence/tools/ha_history_export.py and
reported ('socket', 'urllib' x3) in "no network/serial/process/dynamic-exec" and ('SUPERVISOR_TOKEN', '__ECCO_NO_SUPERVISOR_TOKEN__') in "no control
vocabulary". The scan is byte-identical now; the only change to what it reads is that this file is no longer among them. Put back into intelligence/tools/
in a scratch copy, the same two checks fail again with the same violations, and [0] shows that scan's own rule data (parsed from its source) still lists
socket, urllib and supervisor_token, all of which this exporter legitimately uses (it runs only on the Home Assistant host, never inside the engine).

  [0] static scan of the real exporter against rules (a)-(e), its location, and the arithmetic scan it is not exempted from (runs first, no network)
  [1] request validation: base64 JSON, entity ids, period limits, the proxy address is the only one accepted
  [2] raw history over GET, one entity and one window per request; `unavailable` is kept; duplicates merge
  [3] statistics over the websocket: the auth message and ONE read-only query per entity, nothing else
  [4] the token is never printed or written; no token -> exit 42; a refused token -> exit 3
  [5] run exactly as on the host (`python3 -I - <arg> < script`); GET only; no write or service vocabulary in the source
  [6] safety (a) read-only access to approved data sources: every request recorded at runtime, the base allow-list, seeded violations of the source rules
  [7] safety (b) no control commands, service calls or writes: seeded violations of the no-write rules
  [8] safety (c) no dynamic code execution, no unintended subprocess: seeded violations, and main() opens no file and starts no process
  [9] safety (d) no leakage of credentials or private information: runtime (exit 0/2/3/42, websocket, stdin run, exception text) and seeded violations
 [10] safety (e) no runtime dependency from the Intelligence engine: seeded violations, the tree walk, and an import probe of every engine module
Each static rule is a scan_*() function over source text that returns violation strings. Every rule is proven with a seeded violating snippet
(it IS detected, by the named rule) and a clean control, then asserted clean on the real exporter in [0], so a rule that silently stops firing fails here.
Synthetic data only; the fake server listens on 127.0.0.1 for the duration of the test.
Run: python -I -B -X utf8 tools/tests/test_ha_history_export.py"""

from __future__ import annotations

import ast
import base64
import builtins
import hashlib
import io
import ipaddress
import json
import os
import re
import socket as _socket
import struct
import subprocess
import sys
import tempfile
import threading
import traceback
import urllib.request as _urlreq
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path, PurePath
from urllib.parse import parse_qs, unquote, urlparse

HERE = Path(__file__).resolve()
TOOLS_DIR = HERE.parents[1]        # <repo>/tools      (the exporter's directory)
ROOT = HERE.parents[2]             # <repo>
sys.path.insert(0, str(TOOLS_DIR))

import ha_history_export as X  # noqa: E402

FAILURES: list[str] = []
TOKEN = "tok-SECRET-VALUE-0123456789"


def check(name: str, condition: bool, detail: str = "") -> None:
    if condition:
        print(f"  PASS  {name}")
    else:
        FAILURES.append(name)
        print(f"  FAIL  {name}" + (f" - {detail}" if detail else ""))


def section(title: str) -> None:
    print(f"\n== {title}")


def b64(obj) -> str:
    return base64.b64encode(json.dumps(obj).encode()).decode()


def refused(obj_or_str) -> bool:
    try:
        X.decode_request(obj_or_str if isinstance(obj_or_str, str) else b64(obj_or_str))
    except X.BadRequest:
        return True
    return False


def ts(y, m, d, h=0, mi=0, s=0) -> float:
    return datetime(y, m, d, h, mi, s, tzinfo=timezone.utc).timestamp()


def iso(t: float) -> str:
    return datetime.fromtimestamp(t, timezone.utc).isoformat()


# ------------------------------------------------------------------------------------------------ fake Supervisor proxy
HISTORY = {   # entity -> [(utc epoch, state)]
    "sensor.fake_pv1_power": [(ts(2026, 11, 1, 6, 0), "0.0"), (ts(2026, 11, 1, 9, 0), "150.5"), (ts(2026, 11, 1, 9, 30), "unavailable"), (ts(2026, 11, 1, 10, 0), "310.2"),
                              (ts(2026, 11, 2, 9, 0), "180.0")],
    "sensor.fake_soc": [(ts(2026, 11, 1, 0, 0), "55"), (ts(2026, 11, 2, 3, 0), "61")],
}
STATS = {"sensor.fake_pv1_power": [{"start": int(ts(2026, 11, 1, 9) * 1000), "end": int(ts(2026, 11, 1, 10) * 1000), "mean": 210.5, "min": 100.0, "max": 400.0},
                                   {"start": int(ts(2026, 11, 1, 10) * 1000), "end": int(ts(2026, 11, 1, 11) * 1000), "mean": 330.0, "min": 200.0, "max": 500.0}]}
LOG: dict = {"requests": [], "ws": [], "auth": [], "http_all": [], "ws_msgs": []}   # http_all: EVERY request the proxy parses, whatever the method; ws_msgs: every websocket message


def frame(obj: dict) -> bytes:
    p = json.dumps(obj).encode()
    n = len(p)
    return bytes([0x81]) + (bytes([n]) if n < 126 else bytes([126]) + struct.pack(">H", n)) + p


def read_client_frame(rfile) -> dict:
    b0, b1 = rfile.read(2)
    n = b1 & 0x7F
    if n == 126:
        n = struct.unpack(">H", rfile.read(2))[0]
    elif n == 127:
        n = struct.unpack(">Q", rfile.read(8))[0]
    mask = rfile.read(4)
    data = bytes(b ^ mask[i % 4] for i, b in enumerate(rfile.read(n)))
    return {"op": b0 & 0x0F, "masked": bool(b1 & 0x80), "msg": json.loads(data) if (b0 & 0x0F) == 1 else data}


class Handler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def log_message(self, *a):
        pass

    def parse_request(self):                                               # record EVERY request, also a POST/PUT/DELETE the proxy has no handler for (it would answer 501)
        ok = super().parse_request()
        if ok:
            LOG["http_all"].append({"method": self.command, "path": self.path, "upgrade": self.headers.get("Upgrade", ""), "authorization": self.headers.get("Authorization"),
                                    "has_body": bool(self.headers.get("Content-Length", "0") not in ("", "0"))})
        return ok

    def do_GET(self):
        u = urlparse(self.path)
        LOG["requests"].append(("GET", self.path))
        if self.headers.get("Upgrade", "").lower() == "websocket" and u.path == "/core/websocket":
            return self.websocket()
        if self.headers.get("Authorization") != "Bearer " + TOKEN:
            self.send_response(401)
            self.send_header("Content-Length", "0")
            self.end_headers()
            return
        if not u.path.startswith("/core/api/history/period/"):
            self.send_response(404)
            self.send_header("Content-Length", "0")
            self.end_headers()
            return
        q = parse_qs(u.query)
        ent = q["filter_entity_id"][0]
        t0 = datetime.fromisoformat(unquote(u.path.rsplit("/", 1)[1])).timestamp()
        t1 = datetime.fromisoformat(q["end_time"][0]).timestamp()
        rows = HISTORY.get(ent, [])
        before = [r for r in rows if r[0] <= t0]
        inside = [r for r in rows if t0 < r[0] < t1]
        series = []
        if before:
            series.append({"entity_id": ent, "state": before[-1][1], "last_changed": iso(t0)})     # HA reports the state at the start of the window
        series += [{"state": s, "last_changed": iso(t)} for t, s in inside]
        body = json.dumps([series] if series else []).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def websocket(self):
        key = self.headers["Sec-WebSocket-Key"]
        acc = base64.b64encode(hashlib.sha1((key + X.WS_GUID).encode()).digest()).decode()
        self.wfile.write(f"HTTP/1.1 101 Switching Protocols\r\nUpgrade: websocket\r\nConnection: Upgrade\r\nSec-WebSocket-Accept: {acc}\r\n\r\n".encode())
        self.wfile.write(frame({"type": "auth_required", "ha_version": "fake"}))
        self.wfile.flush()
        auth = read_client_frame(self.rfile)
        LOG["ws_msgs"].append(auth["msg"])
        LOG["ws"].append(auth["msg"]["type"])
        LOG["auth"].append(auth["msg"].get("access_token"))
        if auth["msg"].get("access_token") != TOKEN:
            self.wfile.write(frame({"type": "auth_invalid"}))
            self.wfile.flush()
            return
        self.wfile.write(frame({"type": "auth_ok"}))
        self.wfile.flush()
        while True:
            try:
                cmd = read_client_frame(self.rfile)
            except (ValueError, TypeError):
                return
            if cmd["op"] != 1:                                              # the client's pong (masked, as required)
                LOG["pongs"] = LOG.get("pongs", 0) + (1 if cmd["masked"] else 0)
                continue
            m = cmd["msg"]
            LOG["ws_msgs"].append(m)
            LOG["ws"].append(m["type"])
            if m["type"] != "recorder/statistics_during_period":
                self.wfile.write(frame({"id": m.get("id"), "type": "result", "success": False}))
                self.wfile.flush()
                continue
            self.wfile.write(bytes([0x89, 4]) + b"ping")                      # a ping before the answer: the client must pong and carry on
            res = {m["statistic_ids"][0]: STATS.get(m["statistic_ids"][0], [])}
            self.wfile.write(frame({"id": m["id"], "type": "result", "success": True, "result": res}))
            self.wfile.flush()
            LOG["ws"].append(("period", m["period"], tuple(m["types"])))
            if len(LOG["ws"]) > 40:
                return


srv = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
srv.daemon_threads = True
PORT = srv.server_address[1]
threading.Thread(target=srv.serve_forever, daemon=True).start()
BASE = f"http://127.0.0.1:{PORT}/core"
S0, S1 = "2026-11-01T00:00:00+00:00", "2026-11-03T00:00:00+00:00"


# ================================================================================================ exporter safety scans: source text -> violation strings
# One function per owner requirement (a)-(e). They are importable and take plain source text, so each rule is proven twice in [6]-[10]: a seeded
# violating snippet MUST be reported (positive control), and the real exporter MUST come back clean. The rules only look at the exporter (or, for
# (e), at the Intelligence engine files); none of them is an allow-list entry for anything the Intelligence arithmetic scan forbids there.
def _parse(text: str):
    tree = ast.parse(text)
    parents: dict = {}
    for n in ast.walk(tree):
        for c in ast.iter_child_nodes(n):
            parents[c] = n
    docs = {n.body[0].value for n in ast.walk(tree)                      # module / class / function docstrings: documentation, not executable strings
            if isinstance(n, (ast.Module, ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)) and n.body and isinstance(n.body[0], ast.Expr)
            and isinstance(n.body[0].value, ast.Constant) and isinstance(n.body[0].value.value, str)}
    return tree, parents, docs


def _dotted(node):
    parts = []
    while isinstance(node, ast.Attribute):
        parts.append(node.attr)
        node = node.value
    if isinstance(node, ast.Name):
        parts.append(node.id)
        return ".".join(reversed(parts))
    return None


def _strings(tree, docs=frozenset(), skip_docs=False):
    return [(n, n.value) for n in ast.walk(tree) if isinstance(n, ast.Constant) and isinstance(n.value, str) and not (skip_docs and n in docs)]


def _fold(n):
    """The constant str / bytes value of a literal or of a '+' chain of literals of one type, else None."""
    if isinstance(n, ast.Constant) and isinstance(n.value, (str, bytes)):
        return n.value
    if isinstance(n, ast.BinOp) and isinstance(n.op, ast.Add):
        a, b = _fold(n.left), _fold(n.right)
        if a is not None and b is not None and type(a) is type(b):
            return a + b
    return None


def _extra_strings(tree):
    """Bytes constants (read as latin-1) and constant concatenations ('PO' + 'ST', b'/api/' + b'services'): what is SENT matters, not only str literals."""
    out = []
    for n in ast.walk(tree):
        if isinstance(n, ast.Constant) and isinstance(n.value, bytes):
            out.append((n, n.value.decode("latin-1")))
        elif isinstance(n, ast.BinOp) and isinstance(n.op, ast.Add):
            f = _fold(n)
            if f is not None:
                out.append((n, f if isinstance(f, str) else f.decode("latin-1")))
    return out


def _enclosing_function(node, parents):
    while node in parents:
        node = parents[node]
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            return node.name
    return None


def _call_name(node: ast.Call) -> str:
    f = node.func
    return f.id if isinstance(f, ast.Name) else f.attr if isinstance(f, ast.Attribute) else ""


def _imports(tree):
    """(lineno, level, root module, full module, imported names, any alias) for every import statement."""
    out = []
    for n in ast.walk(tree):
        if isinstance(n, ast.Import):
            for a in n.names:
                out.append((n.lineno, 0, a.name.split(".")[0], a.name, [], bool(a.asname)))
        elif isinstance(n, ast.ImportFrom):
            mod = n.module or ""
            out.append((n.lineno, n.level, mod.split(".")[0], mod, [a.name for a in n.names], any(a.asname for a in n.names)))
    return out


# ---- (a) read-only access to approved data sources --------------------------------------------------------------------------------
IMPORT_ALLOWLIST = ("__future__", "base64", "datetime", "hashlib", "json", "os", "re", "socket", "struct", "sys", "urllib")   # the exporter's whole import surface
FROM_ALLOWED = {"urllib.request": {"Request", "urlopen"}, "urllib.parse": {"urlparse", "quote"}, "urllib.error": {"HTTPError", "URLError"},
                "socket": {"socket", "create_connection"}, "os": {"urandom", "environ"}}
CHAIN_ALLOWED = {"urllib.request.Request", "urllib.request.urlopen", "urllib.parse.urlparse", "urllib.parse.quote", "urllib.error.HTTPError",
                 "urllib.error.URLError", "socket.socket", "socket.create_connection"}
WS_TYPES_ALLOWED = {"auth", "recorder/statistics_during_period"}              # the only two websocket message types the exporter may ever send
HOSTS_EXPECTED = ("supervisor", "localhost", "127.0.0.1")
DEFAULT_BASE_EXPECTED = "http://supervisor/core"
RAW_SOCKET_ATTRS = {"bind", "listen", "accept", "connect", "connect_ex", "sendto", "recvfrom", "setsockopt", "makefile", "detach", "gethostbyname", "getaddrinfo"}


def scan_approved_sources(text: str) -> list[str]:
    tree, parents, docs = _parse(text)
    v: list[str] = []
    for ln, level, root, full, names, alias in _imports(tree):
        if level:
            v.append(f"A1 line {ln}: relative import")
        elif root not in IMPORT_ALLOWLIST:
            v.append(f"A1 line {ln}: import of {full or root} is outside the exporter's allow-list {IMPORT_ALLOWLIST}")
        if names and not level:
            if "*" in names:
                v.append(f"A1 line {ln}: star import from {full}")
            elif full in FROM_ALLOWED:
                v += [f"A2 line {ln}: from {full} import {x} is outside the allow-list" for x in names if x not in FROM_ALLOWED[full]]
            elif root in ("urllib", "socket", "os"):
                v.append(f"A2 line {ln}: from {full} import {', '.join(names)} is outside the allow-list")
    for n in ast.walk(tree):                                                       # only the named urllib / socket entry points may be touched
        if isinstance(n, ast.Attribute) and not (isinstance(parents.get(n), ast.Attribute) and parents[n].value is n):
            d = _dotted(n)
            if d and d.split(".")[0] in ("urllib", "socket") and d not in CHAIN_ALLOWED:
                v.append(f"A2 line {n.lineno}: {d} is not an approved network entry point")
        if isinstance(n, ast.Name) and n.id in ("urllib", "socket") and not (isinstance(parents.get(n), ast.Attribute) and parents[n].value is n):
            v.append(f"A2 line {n.lineno}: bare use of the {n.id} module")
        if isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute) and n.func.attr in RAW_SOCKET_ATTRS:
            v.append(f"A3 line {n.lineno}: raw socket call .{n.func.attr}() (only socket.create_connection is approved)")
    calls = [_call_name(n) for n in ast.walk(tree) if isinstance(n, ast.Call)]
    for fn, label in (("urlopen", "HTTP"), ("create_connection", "websocket")):
        if calls.count(fn) != 1:
            v.append(f"A4: {calls.count(fn)} {fn}() call sites; exactly one {label} entry point is approved")
    for n in ast.walk(tree):                                                       # websocket messages: a dict with a "type" key
        if isinstance(n, ast.Dict):
            for k, val in zip(n.keys, n.values):
                if isinstance(k, ast.Constant) and k.value == "type":
                    if not (isinstance(val, ast.Constant) and val.value in WS_TYPES_ALLOWED):
                        v.append(f"A5 line {n.lineno}: message type {ast.unparse(val)} is not one of {sorted(WS_TYPES_ALLOWED)}")
        if isinstance(n, ast.Call) and _call_name(n) == "dict":                    # dict(type=...) builds the same message
            for k in n.keywords:
                if k.arg == "type" and not (isinstance(k.value, ast.Constant) and k.value.value in WS_TYPES_ALLOWED):
                    v.append(f"A5 line {n.lineno}: message type {ast.unparse(k.value)} (dict(type=...)) is not one of {sorted(WS_TYPES_ALLOWED)}")
        if isinstance(n, ast.Subscript) and isinstance(n.ctx, ast.Store) and isinstance(n.slice, ast.Constant) and n.slice.value == "type":
            v.append(f"A5 line {n.lineno}: a message 'type' assigned by subscript (build each message as one dict literal)")
    found = {}
    for n in ast.walk(tree):
        if isinstance(n, ast.Assign) and len(n.targets) == 1 and isinstance(n.targets[0], ast.Name) and n.targets[0].id in ("ALLOWED_HOSTS", "DEFAULT_BASE"):
            try:
                found[n.targets[0].id] = ast.literal_eval(n.value)
            except ValueError:
                found[n.targets[0].id] = None
    for n in ast.walk(tree):                                                       # the two constants are assigned once and never augmented afterwards
        if isinstance(n, ast.AugAssign) and isinstance(n.target, ast.Name) and n.target.id in ("ALLOWED_HOSTS", "DEFAULT_BASE"):
            v.append(f"A6 line {n.lineno}: {n.target.id} is augmented after its definition")
    if found.get("ALLOWED_HOSTS") != HOSTS_EXPECTED:
        v.append(f"A6: ALLOWED_HOSTS is {found.get('ALLOWED_HOSTS')!r}, expected {HOSTS_EXPECTED!r}")
    if found.get("DEFAULT_BASE") != DEFAULT_BASE_EXPECTED:
        v.append(f"A6: DEFAULT_BASE is {found.get('DEFAULT_BASE')!r}, expected {DEFAULT_BASE_EXPECTED!r}")
    return v


# ---- (b) no control commands, service calls or writes -----------------------------------------------------------------------------
WRITE_VOCAB = ("call_service", "api/services", "/services/", "turn_on", "turn_off", "set_value", "set_state", "api/states", "fire_event", "api/events",
               "write_register", "modbus", "esphome.", "mqtt", "publish")
HTTP_VERB_RE = re.compile(r"\b(?:POST|PUT|DELETE|PATCH)\b|^(?:HEAD|OPTIONS|CONNECT|TRACE)\s")
FILE_OP_NAMES = {"open", "write_text", "write_bytes", "unlink", "rmdir", "mkdir", "makedirs", "remove", "removedirs", "rename", "renames", "truncate", "touch",
                 "chmod", "chown", "symlink_to", "hardlink_to", "rmtree", "copyfile", "copytree", "urlretrieve", "NamedTemporaryFile", "mkstemp", "mkdtemp",
                 "TemporaryFile", "writelines"}
HTTP_CLIENT_BASES = {"Request", "BaseHandler", "HTTPHandler", "OpenerDirector", "HTTPDefaultErrorHandler"}


def scan_no_writes(text: str) -> list[str]:
    tree, parents, docs = _parse(text)
    v: list[str] = []
    for n in ast.walk(tree):
        if isinstance(n, ast.Call):
            name, enc = _call_name(n), _enclosing_function(n, parents)
            if name == "Request":
                meth = [k.value for k in n.keywords if k.arg == "method"]
                if not (len(meth) == 1 and isinstance(meth[0], ast.Constant) and meth[0].value == "GET"):
                    v.append(f"B1 line {n.lineno}: Request() without the literal method=\"GET\"")
                if len(n.args) > 1:
                    v.append(f"B1 line {n.lineno}: Request() with more than the url positional (a body would make it a POST)")
            elif any(k.arg == "method" for k in n.keywords):
                v.append(f"B1 line {n.lineno}: method= passed to {name}()")
            if any(k.arg == "data" for k in n.keywords):
                v.append(f"B2 line {n.lineno}: data= body passed to {name}()")
            if name == "urlopen" and len(n.args) > 1:
                v.append(f"B2 line {n.lineno}: urlopen() with a second positional argument (the request body)")
            if name.lower() in ("post", "put", "delete", "patch"):
                v.append(f"B3 line {n.lineno}: write-style HTTP call {name}()")
            if name in FILE_OP_NAMES:
                v.append(f"B4 line {n.lineno}: file open / write / delete call {name}()")
            if name == "print" and not (isinstance(n.func, ast.Name) and enc == "main" and any(k.arg == "file" and isinstance(k.value, ast.Name) and k.value.id == "err" for k in n.keywords)):
                v.append(f"B5 line {n.lineno}: print() outside main() or not to the err stream")
            if name == "write" and not (isinstance(n.func, ast.Attribute) and isinstance(n.func.value, ast.Name) and n.func.value.id in ("out", "err") and enc == "main"):
                v.append(f"B5 line {n.lineno}: .write() other than out/err inside main()")
            if name == "dump" and not (len(n.args) >= 2 and isinstance(n.args[1], ast.Name) and n.args[1].id == "out" and enc == "main"):
                v.append(f"B5 line {n.lineno}: dump() other than into the out stream inside main()")
        if isinstance(n, ast.Attribute):
            if isinstance(n.ctx, ast.Store) and n.attr in ("data", "method"):
                v.append(f"B2 line {n.lineno}: assignment to .{n.attr} of a request")
            if isinstance(n.value, ast.Name) and n.value.id == "sys" and n.attr in ("stdout", "stderr", "stdin") and _enclosing_function(n, parents) != "main":
                v.append(f"B5 line {n.lineno}: sys.{n.attr} outside main()")
        if isinstance(n, ast.ClassDef):
            for b in n.bases:
                if (_dotted(b) or "").split(".")[-1] in HTTP_CLIENT_BASES:
                    v.append(f"B2 line {n.lineno}: class {n.name} subclasses {_dotted(b)}")
        idents = [n.id] if isinstance(n, ast.Name) else [n.attr] if isinstance(n, ast.Attribute) else [n.name] if isinstance(n, (ast.FunctionDef, ast.ClassDef)) else \
            [n.arg] if isinstance(n, (ast.arg, ast.keyword)) and n.arg else []
        for ident in idents:
            if any(w in ident.lower() for w in WRITE_VOCAB if w.isidentifier()):
                v.append(f"B6 line {getattr(n, 'lineno', 0)}: identifier {ident!r} carries service-call / write vocabulary")
    for n, s in _strings(tree) + _extra_strings(tree):                             # every string constant, docstrings included, plus bytes and constant concatenations
        low = s.lower()
        hit = [w for w in WRITE_VOCAB if w in low]
        if hit:
            v.append(f"B6 line {n.lineno}: string holds service-call / write vocabulary {hit}")
        if HTTP_VERB_RE.search(s):
            v.append(f"B3 line {n.lineno}: string names a write-style HTTP verb")
    return v


# ---- (c) no dynamic code execution, no unintended subprocess ----------------------------------------------------------------------
DYN_BANNED_MODULES = ("subprocess", "multiprocessing", "ctypes", "importlib", "pickle", "marshal", "shelve", "pty", "runpy", "pdb", "code", "codeop",
                      "imp", "pkgutil", "zipimport", "builtins", "shutil", "tempfile", "sqlite3")
DYN_BANNED_NAMES = {"exec", "eval", "compile", "__import__", "breakpoint", "execfile", "getattr", "setattr", "delattr", "globals", "locals", "vars",
                    "__builtins__", "system", "popen", "Popen"}
DYN_BANNED_ATTRS = {"system", "popen", "fork", "forkpty", "startfile", "Popen", "check_output", "check_call", "import_module", "run_path", "run_module",
                    "exec_module", "load_module"}
OS_ALLOWED = {"urandom", "environ"}
SYS_ALLOWED = {"argv", "stdout", "stderr", "exit"}


def scan_dynamic_exec(text: str) -> list[str]:
    tree, parents, docs = _parse(text)
    v: list[str] = []
    for ln, level, root, full, names, alias in _imports(tree):
        if not level and root in DYN_BANNED_MODULES:
            v.append(f"C1 line {ln}: imports {full}")
        if not level and root == "os" and full != "os":
            v.append(f"C1 line {ln}: imports {full} (only 'import os' for urandom / environ)")
        if not level and root == "os" and names:
            v += [f"C3 line {ln}: from os import {x}" for x in names if x not in OS_ALLOWED]
        if alias:
            v.append(f"C1 line {ln}: import alias (it would hide a module name from these scans)")
        if "*" in names:
            v.append(f"C1 line {ln}: star import")
    for n in ast.walk(tree):
        if isinstance(n, ast.Call):
            f = n.func
            if isinstance(f, ast.Name) and f.id in DYN_BANNED_NAMES:
                v.append(f"C2 line {n.lineno}: call to {f.id}()")
            elif isinstance(f, ast.Attribute) and (f.attr in DYN_BANNED_ATTRS or f.attr.startswith(("exec", "spawn")) or (f.attr == "compile" and _dotted(f.value) != "re")):
                v.append(f"C2 line {n.lineno}: call to .{f.attr}()")
        if isinstance(n, ast.Name) and n.id in ("__builtins__", "__loader__", "__spec__"):
            v.append(f"C2 line {n.lineno}: reference to {n.id}")
        if (isinstance(n, ast.Name) and isinstance(n.ctx, ast.Load) and n.id in DYN_BANNED_NAMES
                and not (isinstance(parents.get(n), ast.Call) and parents[n].func is n)):          # _e = eval, object_hook=eval: not called here, callable later
            v.append(f"C2 line {n.lineno}: reference to {n.id} without calling it (an alias or a callback can be called later)")
        if isinstance(n, ast.Attribute) and isinstance(n.value, ast.Name):
            if n.value.id == "os" and n.attr not in OS_ALLOWED:
                v.append(f"C3 line {n.lineno}: os.{n.attr} (only os.urandom and os.environ are allowed)")
            if n.value.id == "sys" and n.attr not in SYS_ALLOWED:
                v.append(f"C3 line {n.lineno}: sys.{n.attr} (only argv, stdout, stderr and exit are allowed)")
        if isinstance(n, ast.Name) and n.id in ("os", "sys") and not (isinstance(parents.get(n), ast.Attribute) and parents[n].value is n):
            v.append(f"C3 line {n.lineno}: bare use of the {n.id} module")
    return v


# ---- (d) no leakage of credentials or private information -------------------------------------------------------------------------
ENTITY_DOMAINS = ("sensor", "binary_sensor", "switch", "number", "input_number", "input_boolean", "input_select", "input_text", "input_datetime", "input_button",
                  "light", "climate", "cover", "fan", "weather", "automation", "scene", "person", "device_tracker")
ENTITY_RE = re.compile(r"(?<![\w.])(?:" + "|".join(ENTITY_DOMAINS) + r")\.[a-z_][a-z0-9_]*")
EMAIL_RE = re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+")
COORD_RE = re.compile(r"(?<![\w.])[-+]?\d{1,3}\.\d{4,}(?![\w.])|(?<![A-Za-z])(?:latitude|longitude|lng)(?![A-Za-z])", re.I)
URL_RE = re.compile(r"\b[A-Za-z][A-Za-z0-9+.-]*://[^\s\"'<>)\]},;]+")
LONG_TOKEN_RE = re.compile(r"^[A-Za-z0-9_\-+/=.]{32,}$")                          # 32+ characters, no spaces ...
JWT_OR_BEARER_RE = re.compile(r"^eyJ[A-Za-z0-9_-]{8,}|\bBearer\s+\S{8,}")         # ... or a JWT prefix / a hard-coded bearer value


def _secret_like(s: str) -> bool:
    long_mixed = bool(LONG_TOKEN_RE.match(s)) and re.search(r"\d", s) is not None and re.search(r"[A-Za-z]", s) is not None    # letters AND digits (not a plain identifier path)
    return (long_mixed or bool(JWT_OR_BEARER_RE.search(s))) and s != RFC6455_GUID
RFC6455_GUID = "258EAFA5-E914-47DA-95CA-C5AB0DC85B11"                             # the public websocket handshake constant (RFC 6455 section 1.3), not a secret
TOKEN_STRINGS_ALLOWED = {"SUPERVISOR_TOKEN", "__ECCO_NO_SUPERVISOR_TOKEN__", "access_token"}
TOKEN_SINKS_OWN = {"export", "fetch_history", "fetch_statistics", "_get_json"}
ENV_DEFAULT = ast.dump(ast.parse("environ = os.environ if environ is None else environ").body[0])


def _token_use_ok(n, parents) -> bool:
    """A read of the token variable is allowed in exactly four places; everything else (print, write, f-string, format, raise, return, alias...) is a leak."""
    p = parents.get(n)
    if isinstance(p, ast.Call) and n in p.args and isinstance(p.func, ast.Name) and p.func.id in TOKEN_SINKS_OWN:
        return True                                                                # handed on to the exporter's own fetch functions
    if isinstance(p, ast.BinOp) and isinstance(p.op, ast.Add) and p.right is n and isinstance(p.left, ast.Constant) and p.left.value == "Bearer ":
        d = parents.get(p)                                                         # "Bearer " + token, as the Authorization header of the Request
        kw = parents.get(d)
        return (isinstance(d, ast.Dict) and any(val is p and isinstance(k, ast.Constant) and k.value == "Authorization" for k, val in zip(d.keys, d.values))
                and isinstance(kw, ast.keyword) and kw.arg == "headers" and isinstance(parents.get(kw), ast.Call) and _call_name(parents[kw]) == "Request")
    if isinstance(p, ast.Dict):                                                    # exactly {"type": "auth", "access_token": token}, straight into _ws_send
        c = parents.get(p)
        keys = sorted((k.value if isinstance(k, ast.Constant) else "?") for k in p.keys)
        is_auth = any(isinstance(k, ast.Constant) and k.value == "type" and isinstance(val, ast.Constant) and val.value == "auth" for k, val in zip(p.keys, p.values))
        return (any(val is n and isinstance(k, ast.Constant) and k.value == "access_token" for k, val in zip(p.keys, p.values))
                and keys == ["access_token", "type"] and is_auth and isinstance(c, ast.Call) and _call_name(c) == "_ws_send")
    if isinstance(p, ast.UnaryOp) and isinstance(p.op, ast.Not):
        return isinstance(parents.get(p), ast.If)                                  # `if not token:`
    return False


def scan_leakage(text: str) -> list[str]:
    tree, parents, docs = _parse(text)
    v: list[str] = []
    for tok in re.findall(r"[0-9A-Fa-f:.]{3,}", text):                              # IP literals (comments and strings alike): only loopback
        try:
            ip = ipaddress.ip_address(tok.strip(":."))
        except ValueError:
            continue
        if str(ip) != "127.0.0.1":
            v.append(f"D1: IP address literal {tok!r} (only 127.0.0.1 is allowed)")
    base = DEFAULT_BASE_EXPECTED
    for n in ast.walk(tree):
        if isinstance(n, ast.Assign) and any(isinstance(t, ast.Name) and t.id == "DEFAULT_BASE" for t in n.targets) and isinstance(n.value, ast.Constant):
            base = n.value.value
    for u in URL_RE.findall(text):
        if not u.startswith(base):
            v.append(f"D2: URL {u!r} is not the default supervisor base {base!r}")
    v += [f"D3: entity id {m!r}" for m in ENTITY_RE.findall(text)]
    v += [f"D4: e-mail address {m!r}" for m in EMAIL_RE.findall(text)]
    v += [f"D5: coordinate-like number or keyword {m!r}" for m in COORD_RE.findall(text)]
    for n, s in _strings(tree, docs, skip_docs=True):
        if _secret_like(s):
            v.append(f"D6 line {n.lineno}: secret-like string literal")
        if "token" in s.lower() and s not in TOKEN_STRINGS_ALLOWED:
            v.append(f"D7 line {n.lineno}: string {s[:30]!r} names a token (only {sorted(TOKEN_STRINGS_ALLOWED)} may appear)")
    for n in ast.walk(tree):
        if isinstance(n, ast.Name) and n.id == "token":
            if isinstance(n.ctx, ast.Load) and not _token_use_ok(n, parents):
                v.append(f"D8 line {n.lineno}: token is used outside the Authorization header / websocket auth message / own fetch calls: {ast.unparse(parents.get(n, n))[:60]}")
            if isinstance(n.ctx, ast.Store):
                a = parents.get(n)
                good = (isinstance(a, ast.Assign) and isinstance(a.value, ast.Call) and isinstance(a.value.func, ast.Attribute) and a.value.func.attr == "get"
                        and isinstance(a.value.func.value, ast.Name) and a.value.func.value.id == "environ" and len(a.value.args) == 1
                        and isinstance(a.value.args[0], ast.Constant) and a.value.args[0].value == "SUPERVISOR_TOKEN")
                if not good:
                    v.append(f"D8 line {n.lineno}: token assigned from something other than environ.get('SUPERVISOR_TOKEN')")
        if isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute) and n.func.attr == "get" and n.args and isinstance(n.args[0], ast.Constant) \
                and n.args[0].value == "SUPERVISOR_TOKEN":
            a = parents.get(n)
            if not (isinstance(a, ast.Assign) and len(a.targets) == 1 and isinstance(a.targets[0], ast.Name) and a.targets[0].id == "token"):
                v.append(f"D8 line {n.lineno}: SUPERVISOR_TOKEN read into something other than the 'token' variable")
        is_env = (isinstance(n, ast.Name) and n.id == "environ" and isinstance(n.ctx, ast.Load) and not isinstance(parents.get(n), ast.arg)) \
            or (isinstance(n, ast.Attribute) and _dotted(n) == "os.environ")
        if is_env:
            p, anc = parents.get(n), n
            while anc in parents and not isinstance(anc, ast.stmt):
                anc = parents[anc]
            get_recv = isinstance(p, ast.Attribute) and p.attr == "get" and isinstance(parents.get(p), ast.Call) and len(parents[p].args) == 1 \
                and isinstance(parents[p].args[0], ast.Constant) and parents[p].args[0].value == "SUPERVISOR_TOKEN"
            if not (get_recv or ast.dump(anc) == ENV_DEFAULT):
                v.append(f"D9 line {n.lineno}: the process environment is used other than environ.get('SUPERVISOR_TOKEN') ({ast.unparse(parents.get(n, n))[:50]})")
    return v


def scan_exporter_source(text: str) -> list[str]:
    """Every exporter rule (a)-(d) at once. (e) is about the engine side and lives in scan_engine_source()."""
    return scan_approved_sources(text) + scan_no_writes(text) + scan_dynamic_exec(text) + scan_leakage(text)


# ---- (e) no runtime dependency from the Intelligence engine -----------------------------------------------------------------------
EXPORTER_NAME = "ha_history_export"
DYNLOAD_NAMES = {"__import__", "import_module", "run_path", "run_module", "spec_from_file_location", "load_module", "exec_module", "find_spec",
                 "Popen", "run", "call", "check_call", "check_output", "system", "popen", "exec", "eval", "execfile", "compile"}


def _eval_path(node, env, here):
    """Tiny static evaluator for path expressions (Path(__file__).resolve().parents[2] / "x", os.path.join, f-strings...); None when unknown."""
    def norm(p):
        return PurePath(os.path.normpath(str(p)))

    def ev(n):
        if isinstance(n, ast.Constant) and isinstance(n.value, str):
            return n.value
        if isinstance(n, ast.Name):
            return here if n.id == "__file__" else env.get(n.id)
        if isinstance(n, ast.JoinedStr):
            parts = []
            for p in n.values:
                x = ev(p.value) if isinstance(p, ast.FormattedValue) else (p.value if isinstance(p, ast.Constant) else None)
                if x is None:
                    return None
                parts.append(str(x))
            return "".join(parts)
        if isinstance(n, ast.BinOp):
            a, b = ev(n.left), ev(n.right)
            if a is None or b is None:
                return None
            if isinstance(n.op, ast.Div):
                return norm(PurePath(str(a)) / str(b))
            if isinstance(n.op, ast.Add) and isinstance(a, str) and isinstance(b, str):
                return a + b
            return None
        if isinstance(n, ast.Subscript) and isinstance(n.value, ast.Attribute) and n.value.attr == "parents" and isinstance(n.slice, ast.Constant) \
                and isinstance(n.slice.value, int):
            b = ev(n.value.value)
            try:
                return None if b is None else PurePath(str(b)).parents[n.slice.value]
            except IndexError:
                return None
        if isinstance(n, ast.Attribute) and n.attr == "parent":
            b = ev(n.value)
            return None if b is None else PurePath(str(b)).parent
        if isinstance(n, ast.Call):
            if isinstance(n.func, ast.Attribute) and n.func.attr in ("resolve", "absolute", "expanduser") and not n.args:
                return ev(n.func.value)
            fn, args = _dotted(n.func), [ev(a) for a in n.args]
            if not args or any(a is None for a in args):
                return None
            if fn in ("Path", "PurePath", "pathlib.Path", "pathlib.PurePath", "os.path.join"):
                return norm(PurePath(*[str(a) for a in args]))
            if fn == "str" and len(args) == 1:
                return str(args[0])
            if fn in ("os.path.abspath", "os.path.realpath", "os.path.normpath", "os.fspath") and len(args) == 1:
                return norm(args[0])
            if fn == "os.path.dirname" and len(args) == 1:
                return PurePath(str(args[0])).parent
        return None
    return ev(node)


def scan_engine_source(text: str, path, root) -> list[str]:
    """Rules for ONE Intelligence engine file: it must not import, load, run or point sys.path at the exporter (docstring and comment mentions are documentation)."""
    tree, parents, docs = _parse(text)
    here, root_tools = PurePath(str(path)), PurePath(str(root)) / "tools"
    env: dict = {}
    for st in tree.body:                                                           # module-level ROOT = Path(__file__).resolve().parents[2] style assignments
        if isinstance(st, ast.Assign) and len(st.targets) == 1 and isinstance(st.targets[0], ast.Name):
            val = _eval_path(st.value, env, here)
            if val is not None:
                env[st.targets[0].id] = val

    def under_root_tools(p) -> bool:
        try:
            q = PurePath(str(p))
        except (TypeError, ValueError):
            return False
        return q == root_tools or root_tools in q.parents

    v: list[str] = []
    for ln, level, rootmod, full, names, alias in _imports(tree):
        segs = full.split(".") if full else []
        if EXPORTER_NAME in segs or EXPORTER_NAME in names:
            v.append(f"E1 line {ln}: imports the exporter ({full or ''} {names})")
        if level == 0 and rootmod == "tools":
            v.append(f"E1 line {ln}: imports from the repository's root tools/ directory ({full})")
    for n, s in _strings(tree, docs, skip_docs=True):
        if EXPORTER_NAME in s:
            v.append(f"E2 line {n.lineno}: a string constant names the exporter ({s[:40]!r})")
        if "PYTHONPATH" in s:
            v.append(f"E4 line {n.lineno}: PYTHONPATH named")
    for n in ast.walk(tree):
        if isinstance(n, ast.Call):
            d = _dotted(n.func) or ""
            if _call_name(n) in DYNLOAD_NAMES or d.split(".")[0] in ("importlib", "runpy", "subprocess"):
                exprs = []                                                          # every argument, a list / tuple argument opened up (subprocess.run([...]))
                for a in list(n.args) + [k.value for k in n.keywords]:
                    exprs += list(a.elts) if isinstance(a, (ast.List, ast.Tuple)) else [a]
                paths = [_eval_path(e, env, here) for e in exprs]
                if any(EXPORTER_NAME in s for _, s in _strings(n)) or any(p is not None and under_root_tools(p) for p in paths):
                    v.append(f"E3 line {n.lineno}: {d or _call_name(n)}() names the exporter or the root tools/ directory")
            if d in ("sys.path.insert", "sys.path.append", "sys.path.extend", "site.addsitedir"):
                if d == "sys.path.insert":
                    exprs = n.args[1:2]
                elif d == "sys.path.extend" and n.args and isinstance(n.args[0], (ast.List, ast.Tuple)):
                    exprs = list(n.args[0].elts)
                else:
                    exprs = n.args[:1]
                vals = [_eval_path(e, env, here) for e in exprs]
                if not exprs or any(x is None for x in vals):
                    v.append(f"E4 line {n.lineno}: {d}() with an argument these scans cannot resolve statically")
                v += [f"E4 line {n.lineno}: {d}() points at the root tools/ directory" for x in vals if x is not None and under_root_tools(x)]
        if isinstance(n, (ast.Assign, ast.AugAssign)):
            tg = n.targets if isinstance(n, ast.Assign) else [n.target]
            if any((_dotted(t) or "").startswith("sys.path") or (isinstance(t, ast.Subscript) and (_dotted(t.value) or "").startswith("sys.path")) for t in tg):
                v.append(f"E4 line {n.lineno}: sys.path assigned directly")
        if isinstance(n, ast.BinOp) and isinstance(n.op, ast.Div):
            r = _eval_path(n, env, here)
            if r is not None and under_root_tools(r):
                v.append(f"E5 line {n.lineno}: a path expression resolves into the root tools/ directory ({r})")
    return v


def engine_files(root: Path, package: str = "intelligence") -> list[Path]:
    """Every .py under <package>/ except <package>/tests (the offline test suites may import the exporter; the engine and its tools may not)."""
    base = root / package
    return sorted(p for p in base.rglob("*.py") if p.relative_to(base).parts[0] != "tests")


# ---- helpers for the seeded (positive) controls and the runtime checks ---------------------------------------------------------------
def swap(old: str, new: str):
    """A seed that edits the real exporter source: replace `old` by `new` (a seed that does not apply is a broken seed and counts as NOT detected)."""
    def f(t: str) -> str:
        if old not in t:
            raise LookupError(old)
        return t.replace(old, new, 1)
    return f


def seed_results(scan, base_text: str, seeds) -> list:
    """For each (label, expected rule prefix, snippet-or-edit): apply it to `base_text`, run `scan`, and report whether that rule prefix fired."""
    res = []
    for label, prefix, seed in seeds:
        try:
            hits = scan(seed(base_text) if callable(seed) else base_text + "\n" + seed + "\n")
        except (LookupError, SyntaxError) as exc:
            hits = [f"BROKEN SEED {type(exc).__name__}: {exc}"]
        res.append((label, prefix, any(h.startswith(prefix) for h in hits), hits))
    return res


MAIN_IDENT = threading.get_ident()


class RuntimeGuard:
    """While active, record (and still perform) every builtins.open, subprocess.Popen, os.system / os.popen, socket.create_connection and urlopen call
    made by the test's main thread, i.e. by the exporter being run (the fake proxy runs in other threads and is not recorded)."""

    def __enter__(self):
        self.opened, self.procs, self.sockets, self.http = [], [], [], []
        self._saved = (builtins.open, subprocess.Popen, os.system, os.popen, _socket.create_connection, _urlreq.urlopen)
        g, (o_open, o_proc, o_system, o_popen, o_cc, o_uo) = self, self._saved
        mine = lambda: threading.get_ident() == MAIN_IDENT  # noqa: E731

        def _open(*a, **k):
            if mine():
                g.opened.append(a[:1])
            return o_open(*a, **k)

        def _proc(*a, **k):
            if mine():
                g.procs.append(a[:1])
            return o_proc(*a, **k)

        def _system(*a, **k):
            if mine():
                g.procs.append(("os.system",) + a[:1])
            return o_system(*a, **k)

        def _popen(*a, **k):
            if mine():
                g.procs.append(("os.popen",) + a[:1])
            return o_popen(*a, **k)

        def _cc(addr, *a, **k):
            if mine():
                g.sockets.append(addr[0])
            return o_cc(addr, *a, **k)

        def _uo(req, *a, **k):
            if mine():
                g.http.append((urlparse(req.full_url).hostname, req.get_method(), req.data))
            return o_uo(req, *a, **k)
        builtins.open, subprocess.Popen, os.system, os.popen, _socket.create_connection, _urlreq.urlopen = _open, _proc, _system, _popen, _cc, _uo
        return self

    def __exit__(self, *exc):
        builtins.open, subprocess.Popen, os.system, os.popen, _socket.create_connection, _urlreq.urlopen = self._saved
        return False


def run_main(argv, environ):
    o, e = io.StringIO(), io.StringIO()
    rc = X.main(argv, environ, o, e)
    return rc, o.getvalue(), e.getvalue()


def host_run(arg: str, token=None, extra=None):
    """Run the exporter exactly as on the host: `python3 -I - <arg> < script`, the token (if any) only in the child's environment."""
    env = {k: v for k, v in os.environ.items() if k != "SUPERVISOR_TOKEN"}
    env.update(extra or {})
    if token is not None:
        env["SUPERVISOR_TOKEN"] = token
    p = subprocess.run([sys.executable, "-I", "-B", "-X", "utf8", "-", arg], input=Path(X.__file__).read_bytes(), capture_output=True, env=env, timeout=60)
    return p.returncode, p.stdout.decode("utf-8", "replace"), p.stderr.decode("utf-8", "replace")

# ================================================================================================ definitions for the exporter's OWN safety rules ([0] and [6]-[10])
EXPORTER_PATH = Path(X.__file__).resolve()
EXP_TEXT = EXPORTER_PATH.read_text(encoding="utf-8")
ARITH_PATH = ROOT / "intelligence" / "tests" / "test_intelligence_arithmetic.py"


def all_seeds_detected(label: str, scan, base_text: str, seeds) -> None:
    for name, prefix, ok, hits in seed_results(scan, base_text, seeds):
        check(f"seeded violation is detected ({label}): {name}", ok, f"expected a {prefix} violation, got {hits[:2]}")



# ------------------------------------------------------------------------------------------------ [0] static scan of the real exporter and its place in the tree
# Runs FIRST and needs no network: if the exporter is broken (a POST, an import, a print of the token...) the rule that is broken is named here even
# when a later runtime step would crash on the same defect.
section("[0] static safety scan of the real exporter (rules (a)-(e)), where it lives, and the Intelligence scan it is NOT on any allow-list of")
check("(a) the real exporter passes its own approved-source rules (imports, urllib/socket entry points, websocket types, hosts)", scan_approved_sources(EXP_TEXT) == [], str(scan_approved_sources(EXP_TEXT)[:3]))
check("(b) the real exporter passes its own no-write rules (GET only, no body, no service vocabulary, no file writes, output only to out/err)",
      scan_no_writes(EXP_TEXT) == [], str(scan_no_writes(EXP_TEXT)[:3]))
check("(b) the only Request method literal in the exporter is GET, and there is exactly one Request() call",
      [(c.keywords[[k.arg for k in c.keywords].index("method")].value.value) for c in ast.walk(ast.parse(EXP_TEXT)) if isinstance(c, ast.Call) and _call_name(c) == "Request"
       and "method" in [k.arg for k in c.keywords]] == ["GET"] and sum(1 for c in ast.walk(ast.parse(EXP_TEXT)) if isinstance(c, ast.Call) and _call_name(c) == "Request") == 1)
check("(c) the real exporter passes its own dynamic-execution rules (no banned import, no exec/eval/compile/__import__, os only urandom/environ)",
      scan_dynamic_exec(EXP_TEXT) == [], str(scan_dynamic_exec(EXP_TEXT)[:3]))
check("(c) the exporter's only 'os' attributes are urandom and environ, and its only sys attributes are argv, stdout, stderr and exit",
      {n.attr for n in ast.walk(ast.parse(EXP_TEXT)) if isinstance(n, ast.Attribute) and isinstance(n.value, ast.Name) and n.value.id == "os"} == OS_ALLOWED
      and {n.attr for n in ast.walk(ast.parse(EXP_TEXT)) if isinstance(n, ast.Attribute) and isinstance(n.value, ast.Name) and n.value.id == "sys"} == SYS_ALLOWED)
check("(d) the real exporter passes its own leakage rules (no IP besides 127.0.0.1, no other URL, entity id, e-mail, coordinate, secret literal; token data flow)",
      scan_leakage(EXP_TEXT) == [], str(scan_leakage(EXP_TEXT)[:3]))
check("(d) the exporter's only URL is the default supervisor base, and its only IP literal is 127.0.0.1",
      set(URL_RE.findall(EXP_TEXT)) <= {DEFAULT_BASE_EXPECTED} and "127.0.0.1" in EXP_TEXT and not re.search(r"\b(?!127\.0\.0\.1\b)\d{1,3}(?:\.\d{1,3}){3}\b", EXP_TEXT))
ENGINE = engine_files(ROOT)
ENGINE_HITS = {p.relative_to(ROOT).as_posix(): scan_engine_source(p.read_text(encoding="utf-8"), p, ROOT) for p in ENGINE}
print(f"  {len(ENGINE)} engine files scanned under intelligence/ (tests excluded)")
check("(e) the scan covers every .py under intelligence/ outside intelligence/tests, recursively (the engine, tools/ and prototypes/)",
      len(ENGINE) >= 40 and any(p.parent.name == "tools" for p in ENGINE) and any("prototypes" in p.parts for p in ENGINE) and not any("tests" in p.relative_to(ROOT / "intelligence").parts for p in ENGINE))
check("(e) no engine file imports, loads, runs or points sys.path at the exporter or the repository's root tools/ directory",
      not any(ENGINE_HITS.values()), str({k: v[:2] for k, v in ENGINE_HITS.items() if v}))
EXTRA = [p for pkg in ("ecco_core", "custom_components/ecco_intelligence") for p in engine_files(ROOT, pkg)]
EXTRA_HITS = {p.relative_to(ROOT).as_posix(): scan_engine_source(p.read_text(encoding="utf-8"), p, ROOT) for p in EXTRA}
check("(e) the same holds for ecco_core and the Home Assistant integration (custom_components/ecco_intelligence), tests excluded",
      len(EXTRA) >= 10 and not any(EXTRA_HITS.values()), str({k: v[:2] for k, v in EXTRA_HITS.items() if v}))
imp_roots = {r for _ln, lvl, r, _f, _n, _a in _imports(ast.parse(EXP_TEXT)) if not lvl}
check("(e) the exporter imports only the standard library, and nothing from intelligence, ecco_core, custom_components, tools or registry",
      imp_roots <= set(IMPORT_ALLOWLIST) and all(m in sys.stdlib_module_names for m in imp_roots) and not imp_roots & {"intelligence", "ecco_core", "custom_components", "tools", "registry"}, str(imp_roots))
ARITH_FILES = sorted(list((ROOT / "intelligence").glob("*.py")) + list((ROOT / "intelligence" / "tools").glob("*.py")))   # the files the Intelligence arithmetic scan reads
check("(e) the exporter file is in the repository's root tools/ directory and NOT inside the intelligence package (so it cannot be reached as intelligence.tools.*)",
      EXPORTER_PATH == TOOLS_DIR / "ha_history_export.py" and TOOLS_DIR == ROOT / "tools" and "intelligence" not in EXPORTER_PATH.relative_to(ROOT).parts
      and not (ROOT / "intelligence" / "tools" / "ha_history_export.py").exists())
check("(e) the exporter is not among the files the Intelligence arithmetic scan reads (intelligence/*.py and intelligence/tools/*.py)",
      EXPORTER_PATH not in [p.resolve() for p in ARITH_FILES] and len(ARITH_FILES) >= 40, str(len(ARITH_FILES)))
ARITH_TEXT = ARITH_PATH.read_text(encoding="utf-8")
ARITH_TREE = ast.parse(ARITH_TEXT)
ARITH_VARS = {}
for node in ast.walk(ARITH_TREE):
    if isinstance(node, ast.Assign) and len(node.targets) == 1 and isinstance(node.targets[0], ast.Name) and node.targets[0].id in ("bad_imports", "vocab", "no_process"):
        ARITH_VARS[node.targets[0].id] = ast.literal_eval(node.value)
check("(e) the Intelligence arithmetic scan holds no mention of the exporter (no allow-list entry, no path exception)", "ha_history_export" not in ARITH_TEXT and "history_export" not in ARITH_TEXT)
check("(e) the Intelligence arithmetic scan still forbids socket, urllib and the supervisor-token vocabulary for the engine and its tools",
      {"socket", "urllib"} <= set(ARITH_VARS.get("bad_imports", ())) and "supervisor_token" in ARITH_VARS.get("vocab", ()), str(ARITH_VARS))
EXP_TREE = ast.parse(EXP_TEXT)
exp_roots = {r for _ln, lvl, r, _f, _n, _a in _imports(EXP_TREE) if not lvl}
exp_vocab = sorted({w for n_, s_ in _strings(EXP_TREE) if len(s_) < 200 for w in ARITH_VARS.get("vocab", ()) if w in s_.lower()})
check("(e) had the exporter stayed in intelligence/tools/, that scan's own rule data would have flagged it: it imports socket and urllib and holds the supervisor-token vocabulary",
      {"socket", "urllib"} <= exp_roots & set(ARITH_VARS.get("bad_imports", ())) and "supervisor_token" in exp_vocab, str((exp_roots, exp_vocab)))


# ------------------------------------------------------------------------------------------------ [1] validation
section("[1] request validation")
good = {"mode": "history", "entities": ["sensor.fake_pv1_power"], "start": S0, "end": S1}
r = X.decode_request(b64(good))
check("a good request decodes, defaulting to the supervisor proxy", r["base"] == X.DEFAULT_BASE and r["mode"] == "history" and r["chunk_hours"] == 24)
check("not base64 / not JSON / not an object are refused", refused("!!!") and refused(base64.b64encode(b"nope").decode()) and refused(base64.b64encode(b"[1]").decode()))
check("a bad mode, empty or malformed entities, duplicates and shell-ish ids are refused",
      refused({**good, "mode": "service"}) and refused({**good, "entities": []}) and refused({**good, "entities": ["sensor.a; rm -rf /"]}) and refused({**good, "entities": ["a", "b"]})
      and refused({**good, "entities": ["sensor.a", "sensor.a"]}) and refused({**good, "entities": [f"sensor.s{i}" for i in range(41)]}))
check("end before start, a naive time and an over-long span are refused",
      refused({**good, "end": S0}) and refused({**good, "start": "2026-11-01T00:00:00"}) and refused({**good, "end": "2027-03-01T00:00:00+00:00"})
      and not refused({**good, "mode": "statistics", "end": "2028-01-01T00:00:00+00:00", "start": "2026-01-01T00:00:00+00:00"}))
check("only the supervisor proxy (or loopback) over http is accepted as the base",
      refused({**good, "base": "http://evil.example/core"}) and refused({**good, "base": "https://supervisor/core"}) and refused({**good, "base": "http://user:pw@supervisor/core"})
      and not refused({**good, "base": "http://supervisor/core"}) and not refused({**good, "base": BASE}))
check("a statistics period other than hour / 5minute is refused", refused({**good, "mode": "statistics", "period": "day"}))

# ------------------------------------------------------------------------------------------------ [2] history
section("[2] raw history over GET")
req = X.decode_request(b64({**good, "entities": ["sensor.fake_pv1_power", "sensor.fake_soc"], "base": BASE, "chunk_hours": 12}))
LOG["requests"].clear()
res = X.export(req, TOKEN)
rows = res["entities"]["sensor.fake_pv1_power"]
print(f"  {len(LOG['requests'])} GET requests for 2 entities over 2 days in 12 h windows; {len(rows)} PV rows")
check("the result carries the format, mode and one row list per entity", res["format"] == X.FORMAT and res["mode"] == "history" and set(res["entities"]) == {"sensor.fake_pv1_power", "sensor.fake_soc"})
check("states are kept as recorded, including 'unavailable'", [r[1] for r in rows if r[0] == ts(2026, 11, 1, 9, 30)] == ["unavailable"] and ["310.2"] in [[r[1]] for r in rows])
check("window starts duplicate the carried state: rows are merged and sorted, no duplicate (time, state)", rows == sorted(rows) and len({(t, s) for t, s in rows}) == len(rows))
check("every request is a GET for ONE entity and one window (8 requests), with the proxy path",
      len(LOG["requests"]) == 8 and all(m == "GET" and p.startswith("/core/api/history/period/") and p.count("filter_entity_id=") == 1 and "minimal_response" in p and "no_attributes" in p
                                      for m, p in LOG["requests"]))
check("the carried start-of-window state appears (the state at the first window start)", rows[0][0] == ts(2026, 11, 1, 0) or rows[0][1] == "0.0" or rows[0][0] <= ts(2026, 11, 1, 6))
try:
    X.export({**req, "base": f"http://127.0.0.1:{PORT}/wrong"}, TOKEN)
    wrong = False
except X.RequestFailed as exc:
    wrong = TOKEN not in str(exc)
check("a failing request raises RequestFailed whose message does not contain the token", wrong)

# ------------------------------------------------------------------------------------------------ [3] statistics
section("[3] statistics over the websocket: auth + one read-only query")
LOG["ws"].clear()
sreq = X.decode_request(b64({"mode": "statistics", "entities": ["sensor.fake_pv1_power", "sensor.fake_unknown"], "start": S0, "end": S1, "period": "hour", "base": BASE}))
sres = X.export(sreq, TOKEN)
srows = sres["entities"]["sensor.fake_pv1_power"]
print("  ws messages:", LOG["ws"])
check("hourly statistics come back as [bucket start (epoch s), mean, min, max, state, sum]", srows == [[ts(2026, 11, 1, 9), 210.5, 100.0, 400.0, None, None], [ts(2026, 11, 1, 10), 330.0, 200.0, 500.0, None, None]], str(srows))
check("an entity with no statistics gives an empty list", sres["entities"]["sensor.fake_unknown"] == [] and sres["period"] == "hour")
types = [m for m in LOG["ws"] if isinstance(m, str)]
check("the ONLY messages sent are one auth and one statistics query per entity (read-only)", types == ["auth", "recorder/statistics_during_period", "recorder/statistics_during_period"], str(types))
check("the query asks for mean/min/max/state/sum at the requested period", ("period", "hour", ("mean", "min", "max", "state", "sum")) in LOG["ws"])
check("a ping in the middle of a reply is answered with a masked pong and the export still completes", len(srows) == 2 and LOG.get("pongs", 0) >= 1)

# ------------------------------------------------------------------------------------------------ [4] token handling
section("[4] the token is never printed; no token / a refused token")
out, err = io.StringIO(), io.StringIO()
rc = X.main([b64({**good, "base": BASE})], {"SUPERVISOR_TOKEN": TOKEN}, out, err)
check("main() writes the JSON to stdout and never the token to stdout or stderr", rc == 0 and json.loads(out.getvalue())["format"] == X.FORMAT and TOKEN not in out.getvalue() + err.getvalue()
      and "SUPERVISOR_TOKEN" not in out.getvalue())
out, err = io.StringIO(), io.StringIO()
rc = X.main([b64({**good, "base": BASE})], {}, out, err)
check("without SUPERVISOR_TOKEN: exit 42 and the same marker the snapshot script uses", rc == 42 and "__ECCO_NO_SUPERVISOR_TOKEN__" in err.getvalue() and out.getvalue() == "")
BAD = "tok-WRONG-0000"
out, err = io.StringIO(), io.StringIO()
rc = X.main([b64({**good, "base": BASE})], {"SUPERVISOR_TOKEN": BAD}, out, err)
check("a refused token: exit 3, the token is not echoed", rc == 3 and BAD not in out.getvalue() + err.getvalue() and "401" in err.getvalue())
out, err = io.StringIO(), io.StringIO()
rc = X.main([b64({**good, "mode": "statistics", "base": BASE})], {"SUPERVISOR_TOKEN": BAD}, out, err)
check("a refused websocket token: exit 3, the token is not echoed", rc == 3 and BAD not in out.getvalue() + err.getvalue())
out, err = io.StringIO(), io.StringIO()
check("a bad request is exit 2 and prints nothing to stdout", X.main(["zzz"], {"SUPERVISOR_TOKEN": TOKEN}, out, err) == 2 and out.getvalue() == "" and TOKEN not in err.getvalue())

# ------------------------------------------------------------------------------------------------ [5] as run on the host, static
section("[5] run exactly as on the host (python3 -I - <arg> < script); static checks")
script = Path(X.__file__)
env = {**os.environ, "SUPERVISOR_TOKEN": TOKEN}
proc = subprocess.run([sys.executable, "-I", "-B", "-X", "utf8", "-", b64({**good, "base": BASE})], input=script.read_bytes(), capture_output=True, env=env, timeout=60)
parsed = json.loads(proc.stdout.decode("utf-8"))
check("piping the script on stdin with the request as the one argument works and prints the JSON", proc.returncode == 0 and parsed["format"] == X.FORMAT and len(parsed["entities"]["sensor.fake_pv1_power"]) >= 4,
      proc.stderr.decode()[:200])
check("the token appears in neither stdout nor stderr of that run", TOKEN.encode() not in proc.stdout + proc.stderr)
proc = subprocess.run([sys.executable, "-I", "-B", "-X", "utf8", "-", b64({**good, "base": BASE})], input=script.read_bytes(), capture_output=True, env={k: v for k, v in env.items() if k != "SUPERVISOR_TOKEN"}, timeout=60)
check("on the host without a token the run exits 42", proc.returncode == 42)
text = script.read_text(encoding="utf-8")
check("the source only ever issues GET requests (method=\"GET\"), no POST / PUT / DELETE / PATCH",
      'method="GET"' in text and not re.search(r"method\s*=\s*['\"](POST|PUT|DELETE|PATCH)", text) and "data=" not in text.replace("data = ", "").replace("data)", ""))
check("no service call, no state write, no other websocket command", not any(w in text.lower() for w in ("/api/services", "call_service", "turn_on", "turn_off", "set_state", "/api/states", "fire_event")))
check("the websocket sends only auth and recorder/statistics_during_period", sorted(set(re.findall(r'"type":\s*"([a-z_/]+)"', text))) == ["auth", "recorder/statistics_during_period"])
check("no print or write ever takes the token", not [ln for ln in text.splitlines() if ("print(" in ln or ".write(" in ln or "dump(" in ln) and "token" in ln.lower().replace("__ecco_no_supervisor_token__", "")])
check("stdlib only (runs on the add-on's python3)", all(m in sys.stdlib_module_names for m in re.findall(r"^(?:import|from) ([a-z_0-9]+)", text, flags=re.M)))

# ------------------------------------------------------------------------------------------------ [6] (a) approved data sources, read-only
section("[6] safety (a): read-only access to approved data sources")
with RuntimeGuard() as g_hist:
    LOG["http_all"].clear()
    X.export(X.decode_request(b64({**good, "entities": ["sensor.fake_pv1_power", "sensor.fake_soc"], "base": BASE, "chunk_hours": 12})), TOKEN)
H_HIST = list(LOG["http_all"])
check("history mode: every request the proxy parsed is a GET with no body and a /api/history/period/ path (8 requests, nothing else)",
      len(H_HIST) == 8 and all(r["method"] == "GET" and not r["has_body"] and r["path"][len("/core"):].startswith("/api/history/period/") for r in H_HIST), str(H_HIST[:1]))
check("history mode: no websocket upgrade, and the HTTP client only ever issued GET without a body to the loopback proxy (its sockets all went there too)",
      not any(r["upgrade"] for r in H_HIST) and len(g_hist.http) == 8 and all(h == ("127.0.0.1", "GET", None) for h in g_hist.http) and set(g_hist.sockets) <= {"127.0.0.1"}, str(g_hist.http[:1]))
with RuntimeGuard() as g_stat:
    LOG["http_all"].clear()
    LOG["ws_msgs"].clear()
    X.export(X.decode_request(b64({"mode": "statistics", "entities": ["sensor.fake_pv1_power", "sensor.fake_unknown"], "start": S0, "end": S1, "period": "5minute", "base": BASE})), TOKEN)
H_STAT, W_STAT = list(LOG["http_all"]), list(LOG["ws_msgs"])
check("statistics mode: the only HTTP request is ONE GET upgrade of /websocket on the proxy base",
      len(H_STAT) == 1 and H_STAT[0]["method"] == "GET" and H_STAT[0]["path"] == "/core/websocket" and H_STAT[0]["upgrade"].lower() == "websocket" and not H_STAT[0]["has_body"], str(H_STAT))
check("statistics mode: the websocket carried one auth message and one recorder/statistics_during_period query per entity, nothing else",
      [m.get("type") for m in W_STAT] == ["auth", "recorder/statistics_during_period", "recorder/statistics_during_period"], str(W_STAT))
check("the auth message holds only type + access_token, and each query only the read-only query fields",
      set(W_STAT[0]) == {"type", "access_token"} and all(set(m) == {"id", "type", "start_time", "end_time", "statistic_ids", "period", "types"} for m in W_STAT[1:]), str([sorted(m) for m in W_STAT]))
check("statistics mode: the only socket the exporter opened went to the loopback proxy, and it used no HTTP client",
      set(g_stat.sockets) == {"127.0.0.1"} and len(g_stat.sockets) == 1 and not g_stat.http, str((g_stat.sockets, g_stat.http)))
check("the base allow-list is exactly supervisor / localhost / 127.0.0.1 and the default base is the supervisor proxy", X.ALLOWED_HOSTS == HOSTS_EXPECTED and X.DEFAULT_BASE == DEFAULT_BASE_EXPECTED)
check("the allow-list accepts the supervisor proxy, localhost and 127.0.0.1 over plain http",
      all(not refused({**good, "base": b}) for b in ("http://supervisor/core", "http://supervisor", "http://localhost:8123/core", "http://127.0.0.1:8123/core", BASE)))
for label, base in (("https", "https://supervisor/core"), ("example.com", "http://example.com/core"), ("a documentation-range address 203.0.113.5", "http://203.0.113.5/core"),
                    ("userinfo with a password", "http://user:pw@supervisor/core"), ("userinfo with a name only", "http://user@supervisor/core"),
                    ("userinfo with an empty name and a password", "http://:pw@supervisor/core"), ("an empty userinfo", "http://@supervisor/core"),
                    ("userinfo on a loopback address with a port", "http://:pw@127.0.0.1:8123/core"),
                    ("an allowed name used as userinfo for another host", "http://supervisor@example.com/core"), ("a query string", "http://supervisor/core?x=1"),
                    ("a fragment", "http://supervisor/core#frag"), ("the ws scheme", "ws://supervisor/core"), ("a look-alike host", "http://supervisor.example.com/core"),
                    ("another loopback address", "http://127.0.0.2/core"), ("IPv6 loopback", "http://[::1]/core"), ("an empty base", "")):
    check(f"the base allow-list refuses {label}", refused({**good, "base": base}), base)
all_seeds_detected("a", scan_approved_sources, EXP_TEXT, [
    ("import requests", "A1", "import requests"),
    ("import http.client", "A1", "import http.client"),
    ("import ssl", "A1", "import ssl"),
    ("from urllib.request import urlretrieve", "A2", "from urllib.request import urlretrieve"),
    ("urllib.request.urlretrieve()", "A2", "urllib.request.urlretrieve('u', 'f')"),
    ("urllib.request.build_opener()", "A2", "urllib.request.build_opener()"),
    ("socket bind", "A3", "_s = socket.socket()\n_s.bind(('127.0.0.1', 0))"),
    ("a second HTTP entry point", "A4", "urllib.request.urlopen(urllib.request.Request('http://supervisor/core', method='GET'))"),
    ("a second raw socket entry point", "A4", "socket.create_connection(('127.0.0.1', 1))"),
    ("a third websocket message type", "A5", "_ws_send(sock, {'type': 'call_service'})"),
    ("a websocket message whose type is not a literal", "A5", "_ws_send(sock, {'type': kind})"),
    ("a websocket message type built by dict(type=...)", "A5", "_ws_send(sock, dict(id=9, type='config_entries/disable'))"),
    ("a websocket message type assigned by subscript", "A5", "_m = {}\n_m['type'] = 'config_entries/disable'"),
    ("ALLOWED_HOSTS augmented after its definition", "A6", "ALLOWED_HOSTS += ('example.com',)"),
    ("a widened ALLOWED_HOSTS", "A6", swap('ALLOWED_HOSTS = ("supervisor", "localhost", "127.0.0.1")', 'ALLOWED_HOSTS = ("supervisor", "localhost", "127.0.0.1", "example.com")')),
    ("a changed DEFAULT_BASE", "A6", swap('DEFAULT_BASE = "http://supervisor/core"', 'DEFAULT_BASE = "http://example.com/core"')),
])
with RuntimeGuard() as g_ctl:                                                      # the runtime recorder itself must see an open, a subprocess and a socket
    open(str(HERE), "rb").close()
    subprocess.run([sys.executable, "-I", "-B", "-c", "pass"], check=True)
    _socket.create_connection(("127.0.0.1", PORT)).close()
check("seeded control: the runtime guard records a file open, a subprocess and a socket connection when they happen", bool(g_ctl.opened) and bool(g_ctl.procs) and g_ctl.sockets == ["127.0.0.1"])

# ------------------------------------------------------------------------------------------------ [7] (b) no control commands, service calls or writes
section("[7] safety (b): no control commands, service calls or writes")
all_seeds_detected("b", scan_no_writes, EXP_TEXT, [
    ("a POST method literal", "B1", swap('method="GET"', 'method="POST"')),
    ("a Request without a method (urllib would POST once data is added)", "B1", swap('urllib.request.Request(url, method="GET", headers=', 'urllib.request.Request(url, headers=')),
    ("a data= body on the request", "B2", swap('method="GET", headers=', 'method="GET", data=b"x", headers=')),
    ("a request body as the second positional argument of urlopen", "B2", swap('urllib.request.urlopen(req, timeout=timeout)', 'urllib.request.urlopen(req, b"x", timeout=timeout)')),
    ("req.method assigned afterwards", "B2", "_r = None\n_r.method = 'PUT'"),
    ("a Request subclass", "B2", "class _Evil(urllib.request.Request):\n    pass"),
    ("a .post() call", "B3", "_session.post('u')"),
    ("a .delete() call", "B3", "_session.delete('u')"),
    ("a POST request line in a string", "B3", "_line = 'POST /api/x HTTP/1.1'"),
    ("a PUT verb in a string", "B3", "_verb = 'PUT'"),
    ("a DELETE verb in a string", "B3", "_verb = 'DELETE'"),
    ("a PATCH verb in a string", "B3", "_verb = 'PATCH'"),
    ("open() for writing", "B4", "open('x', 'w')"),
    ("Path.write_text", "B4", "Path('x').write_text('y')"),
    ("os.remove", "B4", "os.remove('x')"),
    ("a print that goes to stdout inside main()", "B5", swap('print("__ECCO_NO_SUPERVISOR_TOKEN__", file=err)', 'print("__ECCO_NO_SUPERVISOR_TOKEN__")')),
    ("sys.stdout.write outside main()", "B5", "sys.stdout.write('x')"),
    ("a json.dump into something other than the out stream", "B5", swap("json.dump(res, out, separators", "json.dump(res, err, separators")),
    ("a service-call path (api/services)", "B6", "_u = '/api/services/switch/turn_on'"),
    ("a call_service string", "B6", "_c = 'call_service'"),
    ("a set_value string", "B6", "_c = 'number/set_value'"),
    ("a turn_off string", "B6", "_c = 'turn_off'"),
    ("a state-write path (api/states)", "B6", "_c = '/api/states/sensor.x'"),
    ("a write_register string", "B6", "_c = 'write_register'"),
    ("an mqtt publish string", "B6", "_c = 'mqtt.publish'"),
    ("a service-call function name", "B6", "def call_service():\n    pass"),
    ("a POST request line as a bytes literal", "B3", "_line = b'POST /api/x HTTP/1.1'"),
    ("a verb built by concatenation", "B3", "_verb = 'PO' + 'ST'"),
    ("a bytes service path", "B6", "_u = b'/api/services/switch/turn_on'"),
    ("a service path built by concatenation", "B6", "_u = '/api/' + 'services/x'"),
])

# ------------------------------------------------------------------------------------------------ [8] (c) no dynamic code execution, no unintended subprocess
section("[8] safety (c): no dynamic code execution or unintended subprocess execution")
for mod in ("subprocess", "multiprocessing", "ctypes", "importlib", "pickle", "marshal", "shelve", "pty", "runpy", "pdb", "code", "codeop"):
    ok = any(h.startswith("C1") for h in scan_dynamic_exec(EXP_TEXT + f"\nimport {mod}\n"))
    check(f"seeded violation is detected (c): import {mod}", ok)
all_seeds_detected("c", scan_dynamic_exec, EXP_TEXT, [
    ("from subprocess import run", "C1", "from subprocess import run"),
    ("an import alias hiding a module", "C1", "import json as _j"),
    ("exec()", "C2", "exec('1')"),
    ("eval()", "C2", "eval('1')"),
    ("compile()", "C2", "compile('1', 'x', 'eval')"),
    ("eval aliased, not called here", "C2", "_e = eval"),
    ("eval handed on as a callback", "C2", "json.loads('1', object_hook=eval)"),
    ("__import__ aliased, not called here", "C2", "_i = __import__"),
    ("__import__()", "C2", "__import__('os')"),
    ("getattr used to reach os.system", "C2", "getattr(os, 'sys' + 'tem')('x')"),
    ("os.system()", "C3", "os.system('x')"),
    ("os.popen()", "C3", "os.popen('x')"),
    ("os.execv()", "C3", "os.execv('x', [])"),
    ("os.spawnl()", "C3", "os.spawnl(0, 'x')"),
    ("os.fork()", "C3", "os.fork()"),
    ("from os import system", "C3", "from os import system"),
    ("os.getcwd() (any os attribute besides urandom / environ)", "C3", "os.getcwd()"),
    ("sys.modules (any sys attribute besides argv / stdout / stderr / exit)", "C3", "sys.modules['x']"),
    ("sys.path manipulation", "C3", "sys.path.insert(0, 'x')"),
])
check("re.compile() is a regular expression, not dynamic code: it is not mistaken for compile()", scan_dynamic_exec("import re\nX = re.compile('a')\n") == [])
with RuntimeGuard() as g_run:                                                      # the whole exporter, both modes, from main(): no file opened, no process started
    rc_a, _, _ = run_main([b64({**good, "base": BASE})], {"SUPERVISOR_TOKEN": TOKEN})
    rc_b, _, _ = run_main([b64({"mode": "statistics", "entities": ["sensor.fake_pv1_power"], "start": S0, "end": S1, "base": BASE})], {"SUPERVISOR_TOKEN": TOKEN})
check("at runtime, main() in both modes opens no file and starts no process (only the loopback proxy is contacted)",
      rc_a == 0 and rc_b == 0 and not g_run.opened and not g_run.procs and set(g_run.sockets) <= {"127.0.0.1"}, str((g_run.opened, g_run.procs)))

# ------------------------------------------------------------------------------------------------ [9] (d) no leakage of credentials or private information
section("[9] safety (d): no leakage of credentials or private information")
BAD2 = "tok-REFUSED-9876543210"
outcomes = []                                    # (label, secret that was in the environment / sent, rc, stdout, stderr)
for label, argv, env_, secret in (
        ("exit 0 history", [b64({**good, "base": BASE})], {"SUPERVISOR_TOKEN": TOKEN}, TOKEN),
        ("exit 0 statistics (websocket path)", [b64({"mode": "statistics", "entities": ["sensor.fake_pv1_power"], "start": S0, "end": S1, "base": BASE})], {"SUPERVISOR_TOKEN": TOKEN}, TOKEN),
        ("exit 2 bad request", ["zzz"], {"SUPERVISOR_TOKEN": TOKEN}, TOKEN),
        ("exit 2 no argument", [], {"SUPERVISOR_TOKEN": TOKEN}, TOKEN),
        ("exit 3 refused token (history)", [b64({**good, "base": BASE})], {"SUPERVISOR_TOKEN": BAD2}, BAD2),
        ("exit 3 refused token (websocket)", [b64({**good, "mode": "statistics", "base": BASE})], {"SUPERVISOR_TOKEN": BAD2}, BAD2),
        ("exit 3 unreachable proxy", [b64({**good, "base": "http://127.0.0.1:9/core"})], {"SUPERVISOR_TOKEN": TOKEN}, TOKEN),
        ("exit 42 no token (an unrelated variable holds the secret)", [b64({**good, "base": BASE})], {"DECOY": TOKEN}, TOKEN),
        ("exit 42 empty token (an unrelated variable holds the secret)", [b64({**good, "base": BASE})], {"SUPERVISOR_TOKEN": "", "DECOY": TOKEN}, TOKEN)):
    rc_, o_, e_ = run_main(argv, env_)
    outcomes.append((label, secret, rc_, o_, e_))
    want = int(label.split()[1])
    check(f"main() {label}: the exit code is {want} and the token is in neither stdout nor stderr", rc_ == want and secret not in o_ + e_, f"rc={rc_} err={e_[:120]}")
for label, base_ in (("empty name and a password", "http://:pw@supervisor/core"), ("empty userinfo", "http://@supervisor/core")):
    rc_, o_, e_ = run_main([b64({**good, "base": base_})], {"SUPERVISOR_TOKEN": TOKEN})
    check(f"a base with userinfo ({label}) is a clean bad request: exit 2 with a one-line message, no traceback, nothing on stdout, no token anywhere",
          rc_ == 2 and "bad request" in e_ and "Traceback" not in e_ and o_ == "" and TOKEN not in o_ + e_ and e_.count("\n") == 1, f"rc={rc_} err={e_[:120]}")
for label, arg, tok, extra, want in (("exit 0 history", b64({**good, "base": BASE}), TOKEN, None, 0),
                                     ("exit 0 statistics", b64({"mode": "statistics", "entities": ["sensor.fake_pv1_power"], "start": S0, "end": S1, "base": BASE}), TOKEN, None, 0),
                                     ("exit 2 bad request", "zzz", TOKEN, None, 2), ("exit 3 refused token", b64({**good, "base": BASE}), BAD2, None, 3),
                                     ("exit 3 refused websocket token", b64({**good, "mode": "statistics", "base": BASE}), BAD2, None, 3),
                                     ("exit 42 no token", b64({**good, "base": BASE}), None, {"DECOY": TOKEN}, 42)):
    rc_, o_, e_ = host_run(arg, tok, extra)
    check(f"`python3 -I -` stdin run, {label}: the exit code is {want} and neither the token nor the decoy secret is in stdout or stderr",
          rc_ == want and TOKEN not in o_ + e_ and BAD2 not in o_ + e_, f"rc={rc_} err={e_[:120]}")
_probe = _socket.socket()                                                           # a port that is certainly closed, for the connection-refused message
_probe.bind(("127.0.0.1", 0))
CLOSED_PORT = _probe.getsockname()[1]
_probe.close()
msgs = []
for label, fn in (("history, refused token (HTTP 401)", lambda: X.export(X.decode_request(b64({**good, "base": BASE})), BAD2)),
                  ("history, path the proxy does not serve", lambda: X.export(X.decode_request(b64({**good, "base": f"http://127.0.0.1:{PORT}/wrong"})), TOKEN)),
                  ("history, nothing listening", lambda: X.export(X.decode_request(b64({**good, "base": f"http://127.0.0.1:{CLOSED_PORT}/core"})), TOKEN)),
                  ("statistics, refused websocket token", lambda: X.export(X.decode_request(b64({**good, "mode": "statistics", "base": BASE})), BAD2)),
                  ("statistics, handshake refused", lambda: X.export(X.decode_request(b64({**good, "mode": "statistics", "base": f"http://127.0.0.1:{PORT}/wrong"})), TOKEN)),
                  ("statistics, nothing listening", lambda: X.export(X.decode_request(b64({**good, "mode": "statistics", "base": f"http://127.0.0.1:{CLOSED_PORT}/core"})), TOKEN))):
    try:
        fn()
        text_ = "NO EXCEPTION"
    except X.RequestFailed as exc:
        text_ = f"{exc} | {exc!r} | {exc.args} | " + "".join(traceback.format_exception(exc))
    msgs.append((label, text_))
    check(f"RequestFailed ({label}): neither the message, repr, args nor the formatted traceback contain the token", text_ != "NO EXCEPTION" and TOKEN not in text_ and BAD2 not in text_, text_[:120])
bad_msgs = []
for bad in ({**good, "mode": "service"}, {**good, "entities": ["sensor.a; rm -rf /"]}, {**good, "start": "nope"}, {**good, "base": "http://example.com/core"}):
    try:
        X.decode_request(b64(bad))
    except X.BadRequest as exc:
        bad_msgs.append(f"{exc} | {exc!r} | " + "".join(traceback.format_exception(exc)))
check("BadRequest messages (four kinds of bad request, the token in the environment) never contain the token", len(bad_msgs) == 4 and all(TOKEN not in m and BAD2 not in m for m in bad_msgs))
check("on the proxy side the token appears only as the Authorization bearer value and as the single websocket access_token, never in a path or a query",
      all(r["authorization"] == "Bearer " + TOKEN for r in H_HIST) and not any(TOKEN in r["path"] for r in H_HIST + H_STAT)
      and sum(1 for m in W_STAT if TOKEN in json.dumps(m)) == 1 and W_STAT[0].get("access_token") == TOKEN)


def wrap(stmt: str) -> str:
    """The seed runs inside a function that has the token variable, like the real code."""
    return "def _leak(token, environ, err, out):\n    " + stmt.replace("\n", "\n    ")


all_seeds_detected("d", scan_leakage, EXP_TEXT, [
    ("a private IPv4 address literal in a string", "D1", "_h = '203.0.113.9'"),
    ("an IPv4 address in a comment", "D1", "# gateway 203.0.113.9"),
    ("an IPv6 address literal", "D1", "_h = '2001:db8::1'"),
    ("an http URL to another host", "D2", "_u = 'http://example.com/x'"),
    ("an https URL", "D2", "_u = 'https://example.com'"),
    ("a URL in a comment", "D2", "# see https://example.com/x"),
    ("a sensor. entity id", "D3", "_e = 'sensor.fake_power'"),
    ("a switch. entity id", "D3", "_e = 'switch.fake_relay'"),
    ("a number. entity id", "D3", "_e = 'number.fake_limit'"),
    ("a binary_sensor. entity id", "D3", "_e = 'binary_sensor.fake_door'"),
    ("an input_boolean. entity id", "D3", "_e = 'input_boolean.fake_flag'"),
    ("an e-mail address in a comment", "D4", "# owner@example.com"),
    ("a coordinate-like number", "D5", "_lat = 12.3456"),
    ("the word latitude", "D5", "_latitude = 0"),
    ("a long hexadecimal token literal", "D6", "_t = 'abcdef0123456789abcdef0123456789abcdef01'"),
    ("a JWT-style literal", "D6", "_t = 'eyJhbGciOiJIUzI1NiJ9'"),
    ("a hard-coded bearer value", "D6", "_t = 'Bearer abcdefghij'"),
    ("a GUID that is not the RFC 6455 constant", "D6", "_g = '258EAFA5-E914-47DA-95CA-C5AB0DC85B12'"),
    ("a string that names a token", "D7", "_m = 'token='"),
    ("print(token)", "D8", wrap("print(token, file=err)")),
    ("err.write(token)", "D8", wrap("err.write(token)")),
    ("an f-string with the token", "D8", wrap("_m = f'{token}'")),
    ("raise with the token", "D8", wrap("raise RequestFailed(token)")),
    ("a %-format with the token", "D8", wrap("_m = '%s' % token")),
    ("str(token)", "D8", wrap("_m = str(token)")),
    ("logging.info(token)", "D8", wrap("logging.info(token)")),
    ("an alias of the token", "D8", wrap("_t = token")),
    ("return token", "D8", wrap("return token")),
    ("json.dump of the token", "D8", wrap("json.dump({'t': token}, out)")),
    ("SUPERVISOR_TOKEN read into another variable", "D8", wrap("_t = environ.get('SUPERVISOR_TOKEN')")),
    ("the token carried in a websocket query message", "D8", wrap("_ws_send(sock, {'id': 1, 'type': 'recorder/statistics_during_period', 'access_token': token})")),
    ("the token in a header other than Authorization", "D8", wrap("_r = urllib.request.Request('u', method='GET', headers={'X-Debug': 'Bearer ' + token})")),
    ("the token passed on to a function that is not one of the exporter's own fetchers", "D8", wrap("_log(token)")),
    ("the whole environment copied", "D9", wrap("_e = dict(environ)")),
    ("os.environ printed", "D9", "print(os.environ)"),
])
check("seeded control: a clean snippet that only builds the Authorization header from the token is NOT reported",
      scan_leakage("def _g(url, token):\n    return urllib.request.Request(url, method='GET', headers={'Authorization': 'Bearer ' + token})\n") == [])

# ------------------------------------------------------------------------------------------------ [10] (e) no runtime dependency from the Intelligence engine
section("[10] safety (e): no runtime dependency from the Intelligence engine; where the exporter lives")
VP = ROOT / "intelligence" / "tools" / "seeded.py"
SEEDED_E = [
    ("import ha_history_export", "E1", "import ha_history_export"),
    ("from ha_history_export import export", "E1", "from ha_history_export import export"),
    ("from tools import ha_history_export", "E1", "from tools import ha_history_export"),
    ("import tools.ha_history_export", "E1", "import tools.ha_history_export"),
    ("from tools import anything (the root tools/ directory is a namespace package)", "E1", "from tools import _safe_paths"),
    ("from . import ha_history_export", "E1", "from . import ha_history_export"),
    ("a string constant naming the exporter", "E2", "_n = 'ha_history_export'"),
    ("__import__('ha_history_export')", "E3", "__import__('ha_history_export')"),
    ("importlib.import_module('ha_history_export')", "E3", "import importlib\nimportlib.import_module('ha_history_export')"),
    ("runpy.run_path on the exporter file", "E3", "import runpy\nrunpy.run_path('tools/ha_history_export.py')"),
    ("subprocess.run of the exporter file", "E3", "import subprocess\nsubprocess.run(['python', 'tools/ha_history_export.py'])"),
    ("exec of code read from a path resolved into the root tools/ directory", "E5", "from pathlib import Path\nexec(open(Path(__file__).resolve().parents[2] / 'tools' / 'x.py').read())"),
    ("sys.path.insert of the root tools/ directory", "E4", "import sys\nfrom pathlib import Path\nsys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'tools'))"),
    ("sys.path.append of ROOT / 'tools'", "E4", "import sys\nfrom pathlib import Path\nROOT = Path(__file__).resolve().parents[2]\nsys.path.append(str(ROOT / 'tools'))"),
    ("sys.path.insert via os.path.join with '..' segments", "E4",
     "import os, sys\nsys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'tools'))"),
    ("sys.path.insert via an f-string", "E4", "import sys\nfrom pathlib import Path\nsys.path.insert(0, f'{Path(__file__).resolve().parents[2]}/tools')"),
    ("sys.path.insert of something the scan cannot resolve", "E4", "import sys\nsys.path.insert(0, _where())"),
    ("sys.path assigned directly", "E4", "import sys\nsys.path = ['x']"),
    ("a PYTHONPATH string", "E4", "_k = 'PYTHONPATH'"),
    ("a path expression into the root tools/ directory", "E5", "from pathlib import Path\n_p = Path(__file__).resolve().parents[2] / 'tools' / 'anything.py'"),
]
for label, prefix, snippet in SEEDED_E:
    hits = scan_engine_source(snippet + "\n", VP, ROOT)
    check(f"seeded violation is detected (e): {label}", any(h.startswith(prefix) for h in hits), f"expected {prefix}, got {hits[:2]}")
for label, snippet in (("sys.path.insert of the repository root (what the intelligence tools do today)", "import sys\nfrom pathlib import Path\nROOT = Path(__file__).resolve().parents[2]\nsys.path.insert(0, str(ROOT))"),
                       ("sys.path.insert of the intelligence directory", "import sys\nfrom pathlib import Path\nsys.path.insert(0, str(Path(__file__).resolve().parents[1]))"),
                       ("a docstring and a comment that mention the exporter", '"""Reads the JSON that ha_history_export.py prints."""\n# see tools/ha_history_export.py\n'),
                       ("a relative import of a sibling intelligence tool", "from .history_convert import make_request")):
    check(f"seeded control: this is NOT reported (e): {label}", scan_engine_source(snippet + "\n", VP, ROOT) == [], str(scan_engine_source(snippet + "\n", VP, ROOT)))
with tempfile.TemporaryDirectory() as td_:                                         # the tree walk itself: recursive, skips exactly intelligence/tests
    tt = Path(td_)
    for rel, body in (("intelligence/engine.py", "x = 1\n"), ("intelligence/tools/a.py", "x = 1\n"), ("intelligence/prototypes/deep/b.py", "import ha_history_export\n"),
                      ("intelligence/tests/t.py", "import ha_history_export\n")):
        (tt / rel).parent.mkdir(parents=True, exist_ok=True)
        (tt / rel).write_text(body, encoding="utf-8")
    walked = engine_files(tt)
    flagged = {p.name for p in walked if scan_engine_source(p.read_text(encoding="utf-8"), p, tt)}
check("seeded control: the tree walk finds a seeded import in a nested engine directory and does not scan intelligence/tests",
      {p.name for p in walked} == {"engine.py", "a.py", "b.py"} and flagged == {"b.py"}, str((walked, flagged)))
probe_head = f"import sys\nsys.path.insert(0, {str(ROOT)!r})\n"
probe_body = ("import importlib, pkgutil\nimport intelligence\n"
              "names = [m.name for m in pkgutil.iter_modules(intelligence.__path__) if not m.ispkg and m.name != '__main__']\n"
              "for n in names:\n    importlib.import_module('intelligence.' + n)\n"
              "importlib.import_module('intelligence.tools.history_convert')\n"
              "print(len(names), 'ha_history_export' in sys.modules)\n")
p1 = subprocess.run([sys.executable, "-I", "-B", "-X", "utf8", "-c", probe_head + probe_body], capture_output=True, timeout=120)
p2 = subprocess.run([sys.executable, "-I", "-B", "-X", "utf8", "-c", probe_head + f"sys.path.insert(0, {str(TOOLS_DIR)!r})\nimport ha_history_export\n" + probe_body], capture_output=True, timeout=120)
out1, out2 = p1.stdout.decode().split(), p2.stdout.decode().split()
check("at runtime, importing every intelligence engine module and intelligence.tools.history_convert never loads ha_history_export",
      p1.returncode == 0 and len(out1) == 2 and int(out1[0]) >= 30 and out1[1] == "False", (p1.stdout + p1.stderr).decode()[-200:])
check("seeded control: the same probe DOES see ha_history_export when it is imported", p2.returncode == 0 and out2[-1] == "True", (p2.stdout + p2.stderr).decode()[-200:])


srv.shutdown()
print("")
if FAILURES:
    print(f"{len(FAILURES)} FAILED: {FAILURES}")
    sys.exit(1)
print("ALL PASSED")
