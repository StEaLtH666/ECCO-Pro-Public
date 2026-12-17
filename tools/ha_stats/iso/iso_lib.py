"""Harness for the ISOLATED test Home Assistant of the statistics lane (source only; SYNTHETIC data; never a live system).

What it does: starts and stops ONE Home Assistant process from a prepared install (a venv, the `hass` launcher and an on-boarding helper that the
operator of the isolated environment provides), on a loopback port, with the recorder database inside the instance's own config directory. It
refuses to start unless the process is in a network namespace with no route out (`assert_isolated`): the isolated instance must not be able to
reach the LAN or the internet, whatever the integrations do on their own.

Environment (all optional):
    ISO_HA_DIR   directory of the isolated install (default ~/iso-ha): venv/bin/python, run_hass.py, tools/ha_iso.py
Nothing here talks to anything but 127.0.0.1.
"""

from __future__ import annotations

import importlib.util
import json
import os
import signal
import socket
import subprocess
import sys
import time
import urllib.error
import urllib.request

ISO = os.environ.get("ISO_HA_DIR", os.path.expanduser("~/iso-ha"))


def load_tool(path: str, name: str = "ha_stats_mod"):
    """Import tools/ha_stats/ha_stats.py by path (the test and the harness share one module object)."""
    if name in sys.modules:
        return sys.modules[name]
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


def assert_isolated() -> None:
    """No route to the outside: a connect to a public address must fail at once with 'network unreachable' (a namespace with only loopback)."""
    try:
        s = socket.create_connection(("1.1.1.1", 443), timeout=2)
        s.close()
    except OSError as exc:
        if getattr(exc, "errno", None) in (101, 113):          # ENETUNREACH, EHOSTUNREACH
            return
        raise SystemExit(f"isolation not proven (connect failed for another reason: {exc!r}); refusing to start Home Assistant")
    raise SystemExit("this process CAN reach the internet: refusing to start Home Assistant (run inside `unshare -rn` with loopback up)")


class Instance:
    def __init__(self, cfg_dir: str, port: int, clock: str | None = None, log_name: str = "hass_stdout.log"):
        self.cfg, self.port, self.clock = cfg_dir, port, clock
        self.proc: subprocess.Popen | None = None
        self.log_path = os.path.join(os.path.dirname(cfg_dir), log_name)
        self.pid_path = os.path.join(os.path.dirname(cfg_dir), "hass.pid")

    # -- process -----------------------------------------------------------------------------------------------
    def start(self, wait_s: float = 150.0) -> None:
        assert_isolated()
        if self.proc is not None and self.proc.poll() is None:
            raise RuntimeError("already started by this harness")
        cmd = [os.path.join(ISO, "venv", "bin", "python"), os.path.join(ISO, "run_hass.py"), self.cfg, "--no-pip"]
        if self.clock:
            cmd += ["--clock", self.clock]
        log = open(self.log_path, "ab")
        self.proc = subprocess.Popen(cmd, cwd=ISO, stdin=subprocess.DEVNULL, stdout=log, stderr=subprocess.STDOUT, start_new_session=True)
        with open(self.pid_path, "w", encoding="ascii") as fh:
            fh.write(str(self.proc.pid))
        self.wait_up(wait_s)

    def wait_up(self, wait_s: float) -> None:
        end = time.monotonic() + wait_s
        while time.monotonic() < end:
            if self.proc is not None and self.proc.poll() is not None:
                raise RuntimeError(f"Home Assistant exited early with code {self.proc.returncode}")
            try:
                with urllib.request.urlopen(f"http://127.0.0.1:{self.port}/manifest.json", timeout=2):
                    return
            except (urllib.error.URLError, OSError):
                time.sleep(1.0)
        raise RuntimeError("Home Assistant did not open its port in time")

    def wait_running(self, wait_s: float = 120.0) -> None:
        """Wait until Home Assistant reports state RUNNING over the websocket (start-up finished)."""
        end = time.monotonic() + wait_s
        mod = load_tool_default()
        while time.monotonic() < end:
            try:
                t = self.transport()
                try:
                    if t.call({"type": "get_config"}).get("state") == "RUNNING":
                        self._promote_http(t)
                        return
                finally:
                    t.close()
            except Exception:                                 # noqa: BLE001 - still starting
                pass
            time.sleep(1.0)
        raise RuntimeError(f"Home Assistant did not reach RUNNING ({mod is not None})")

    @staticmethod
    def _promote_http(t) -> None:
        """Home Assistant 2026.12 migrates the http: block of configuration.yaml to a PENDING trial config and, unless it is promoted within 5 minutes, marks it
        failed, RESTARTS and comes back on the default config (port 8123, all interfaces). Promote it as soon as the instance runs. Nothing pending is not an error."""
        try:
            t.call({"type": "http/config/promote"})
        except Exception:                                      # noqa: BLE001 - nothing pending
            pass

    def stop(self, wait_s: float = 60.0) -> None:
        """Graceful stop of the process THIS harness started, by its pid, then a check that it is gone."""
        p = self.proc
        if p is None:
            return
        if p.poll() is None:
            p.send_signal(signal.SIGTERM)
            try:
                p.wait(wait_s)
            except subprocess.TimeoutExpired:
                p.kill()
                p.wait(10)
        self.proc = None
        if os.path.exists(self.pid_path):
            os.remove(self.pid_path)

    def kill9(self) -> None:
        """A crash (power cut): SIGKILL, no shutdown, the recorder gets no chance to commit."""
        p = self.proc
        if p is not None and p.poll() is None:
            p.kill()
            p.wait(15)
        self.proc = None

    # -- access ----------------------------------------------------------------------------------------------------
    def token(self) -> str:
        with open(os.path.join(self.cfg, ".iso_token"), encoding="utf-8") as fh:
            return fh.read().strip()

    def onboard(self) -> None:
        if os.path.exists(os.path.join(self.cfg, ".iso_token")):
            return
        r = subprocess.run([os.path.join(ISO, "venv", "bin", "python"), os.path.join(ISO, "tools", "ha_iso.py"), "onboard", self.cfg, str(self.port)], capture_output=True, text=True, timeout=120)
        if r.returncode != 0:
            raise RuntimeError("onboarding failed: " + (r.stdout + r.stderr)[-300:])

    def transport(self):
        mod = load_tool_default()
        return mod.WsTransport(f"http://127.0.0.1:{self.port}", self.token()).connect()

    def rest(self, method: str, path: str, data=None):
        body = None if data is None else json.dumps(data).encode()
        req = urllib.request.Request(f"http://127.0.0.1:{self.port}{path}", data=body, method=method,
                                     headers={"Authorization": "Bearer " + self.token(), "Content-Type": "application/json"})
        with urllib.request.urlopen(req, timeout=30) as r:
            raw = r.read()
            return r.status, (json.loads(raw) if raw[:1] in (b"{", b"[") else raw.decode(errors="replace"))

    def set_state(self, entity_id: str, state, attrs: dict | None = None):
        return self.rest("POST", f"/api/states/{entity_id}", {"state": str(state), "attributes": attrs or {}})

    def log_tail(self, n: int = 40) -> str:
        try:
            with open(os.path.join(self.cfg, "home-assistant.log"), encoding="utf-8", errors="replace") as fh:
                return "".join(fh.readlines()[-n:])
        except OSError:
            return ""


_TOOL_PATH = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "ha_stats.py")


def load_tool_default():
    return load_tool(_TOOL_PATH)
