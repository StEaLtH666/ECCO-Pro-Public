"""Loopback-only client of an isolated instance (REST and websocket), plus first-start onboarding.

All requests go to http://127.0.0.1:<port>. The long-lived access token lives in <config>/.iso_token (a TEST credential of the
isolated instance); it is read here and NEVER printed, logged or returned in a result.
"""
from __future__ import annotations

import asyncio
import json
import os
import secrets
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path


class HaError(RuntimeError):
    pass


def _http(method: str, url: str, data=None, headers=None, form: bool = False, timeout: float = 30.0):
    h = dict(headers or {})
    body = None
    if data is not None:
        if form:
            body = urllib.parse.urlencode(data).encode()
            h["Content-Type"] = "application/x-www-form-urlencoded"
        else:
            body = json.dumps(data).encode()
            h["Content-Type"] = "application/json"
    req = urllib.request.Request(url, data=body, headers=h, method=method)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            raw = r.read()
            try:
                return r.status, json.loads(raw) if raw[:1] in (b"{", b"[") else raw.decode(errors="replace")
            except ValueError:
                return r.status, raw.decode(errors="replace")
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode(errors="replace")


class Ha:
    """One isolated instance. `cfg` is the config directory (holds .iso_token), `port` the loopback port."""

    def __init__(self, cfg: str | Path, port: int):
        self.cfg = Path(cfg)
        self.port = int(port)
        self.base = f"http://127.0.0.1:{self.port}"
        self._tok: str | None = None

    # -- token -------------------------------------------------------------------------------------------------------------
    @property
    def token_path(self) -> Path:
        return self.cfg / ".iso_token"

    def token(self) -> str:
        if self._tok is None:
            self._tok = self.token_path.read_text(encoding="utf-8").strip()
        return self._tok

    def _auth(self) -> dict:
        return {"Authorization": "Bearer " + self.token()}

    # -- REST --------------------------------------------------------------------------------------------------------------
    def up(self) -> bool:
        try:
            st, _ = _http("GET", self.base + "/manifest.json", timeout=2.0)
            return st == 200
        except Exception:
            return False

    def states(self) -> list[dict]:
        st, r = _http("GET", self.base + "/api/states", headers=self._auth())
        if st != 200:
            raise HaError(f"states {st}")
        return r

    def state(self, eid: str) -> dict | None:
        st, r = _http("GET", f"{self.base}/api/states/{eid}", headers=self._auth())
        if st == 404:
            return None
        if st != 200:
            raise HaError(f"state {eid} {st}")
        return r

    def set_state(self, eid: str, state: str, attributes: dict | None = None) -> None:
        """Write a state into the state machine (REST). For helper-like entities and for tests of unavailable/unknown handling of
        entities that are NOT backed by the simulator. Entities of the dongle simulator are driven through its own services."""
        st, r = _http("POST", f"{self.base}/api/states/{eid}", {"state": state, "attributes": attributes or {}}, self._auth())
        if st not in (200, 201):
            raise HaError(f"set_state {eid} {st} {str(r)[:200]}")

    def call(self, domain: str, service: str, data: dict | None = None, *, response: bool = False):
        url = f"{self.base}/api/services/{domain}/{service}" + ("?return_response" if response else "")
        st, r = _http("POST", url, data or {}, self._auth(), timeout=60.0)
        if st >= 400:
            raise HaError(f"call {domain}.{service} {st} {str(r)[:300]}")
        return r

    def template(self, text: str):
        st, r = _http("POST", self.base + "/api/template", {"template": text}, self._auth())
        if st != 200:
            raise HaError(f"template {st} {str(r)[:300]}")
        return r

    def fire_event(self, event_type: str, data: dict | None = None) -> None:
        st, r = _http("POST", f"{self.base}/api/events/{event_type}", data or {}, self._auth())
        if st != 200:
            raise HaError(f"event {event_type} {st}")

    def webhook(self, webhook_id: str, body, *, raw: bytes | None = None) -> int:
        """POST to /api/webhook/<id> (the receiver of the runner and the bridge). The id is a TEST secret of the instance
        (secrets.yaml); the caller reads it from there. Returns the HTTP status."""
        url = f"{self.base}/api/webhook/{webhook_id}"
        if raw is not None:
            req = urllib.request.Request(url, data=raw, headers={"Content-Type": "application/json"}, method="POST")
            try:
                with urllib.request.urlopen(req, timeout=15) as r:
                    return r.status
            except urllib.error.HTTPError as e:
                return e.code
        st, _ = _http("POST", url, body, timeout=15.0)
        return st

    def delete_entry(self, entry_id: str) -> bool:
        st, _ = _http("DELETE", f"{self.base}/api/config/config_entries/entry/{entry_id}", headers=self._auth())
        return st == 200

    def ensure_config_entry(self, domain: str) -> dict:
        """Create the single config entry of a user-flow integration (the intelligence kit: one confirm step, no fields) unless one exists. Loopback REST only."""
        have = [e for e in self.ws({"type": "config_entries/get"}).get("result", []) if e.get("domain") == domain]
        if have:
            return {"domain": domain, "entry": "exists", "state": have[0].get("state")}
        st, r = _http("POST", f"{self.base}/api/config/config_entries/flow", {"handler": domain, "show_advanced_options": False}, headers=self._auth())
        if st != 200 or not isinstance(r, dict):
            return {"domain": domain, "entry": "flow refused", "http": st}
        if r.get("type") == "form":
            st, r = _http("POST", f"{self.base}/api/config/config_entries/flow/{r['flow_id']}", {}, headers=self._auth())
        return {"domain": domain, "entry": r.get("type") if isinstance(r, dict) else str(r)[:80], "http": st}

    def error_log(self) -> str:
        st, r = _http("GET", self.base + "/api/error_log", headers=self._auth())
        return r if isinstance(r, str) else json.dumps(r)

    # -- websocket ---------------------------------------------------------------------------------------------------------
    def ws(self, payload: dict | list[dict]):
        """One or several websocket commands over one connection. A list returns the list of results in order."""
        many = isinstance(payload, list)
        cmds = payload if many else [payload]
        return asyncio.run(self._ws(cmds)) if many else asyncio.run(self._ws(cmds))[0]

    async def _ws(self, cmds: list[dict]):
        import aiohttp

        out = []
        async with aiohttp.ClientSession() as s:
            async with s.ws_connect(f"ws://127.0.0.1:{self.port}/api/websocket", max_msg_size=0) as ws:
                await ws.receive_json()
                await ws.send_json({"type": "auth", "access_token": self.token()})
                m = await ws.receive_json()
                if m.get("type") != "auth_ok":
                    raise HaError(f"websocket auth failed: {m.get('type')}")
                for i, c in enumerate(cmds, 1):
                    c = dict(c)
                    c["id"] = i
                    await ws.send_json(c)
                    while True:
                        m = await ws.receive_json()
                        if m.get("id") == i:
                            out.append(m)
                            break
        return out

    def core_state(self) -> str:
        return self.ws({"type": "get_config"})["result"]["state"]

    def entity_registry(self) -> list[dict]:
        return self.ws({"type": "config/entity_registry/list"})["result"]

    def device_registry(self) -> list[dict]:
        return self.ws({"type": "config/device_registry/list"})["result"]

    def system_log(self) -> list[dict]:
        return self.ws({"type": "system_log/list"}).get("result", [])

    def config(self) -> dict:
        return self.ws({"type": "get_config"})["result"]

    # -- waiting -----------------------------------------------------------------------------------------------------------
    def wait_running(self, timeout: float = 240.0) -> bool:
        t0 = time.time()
        while time.time() - t0 < timeout:
            if self.up() and self.token_path.exists():
                try:
                    if self.core_state() == "RUNNING":
                        return True
                except Exception:
                    pass
            time.sleep(2)
        return False

    def wait_settled(self, quiet_s: float = 6.0, timeout: float = 120.0) -> int:
        """Return the entity count once it has not changed for quiet_s seconds (templates and automations create entities late)."""
        t0 = time.time()
        last, since = -1, time.time()
        while time.time() - t0 < timeout:
            n = len(self.states())
            if n != last:
                last, since = n, time.time()
            elif time.time() - since >= quiet_s:
                return n
            time.sleep(1)
        return last


# -- onboarding (first start of a fresh config only) -----------------------------------------------------------------------
def onboard(cfg: str | Path, port: int) -> None:
    cfg = Path(cfg)
    b = f"http://127.0.0.1:{port}"
    st, steps = _http("GET", b + "/api/onboarding")
    if st != 200:
        raise HaError(f"onboarding status {st}")
    client_id = b + "/"
    if not any(s["step"] == "user" and not s["done"] for s in steps):
        raise HaError("user step already done: the token is only written at first onboarding of a fresh config")
    pw = secrets.token_urlsafe(18)
    st, r = _http("POST", b + "/api/onboarding/users",
                  {"client_id": client_id, "name": "Isolated Test", "username": "isotest", "password": pw, "language": "en"})
    if st != 200:
        raise HaError(f"create user failed {st}")
    st, tok = _http("POST", b + "/auth/token", {"grant_type": "authorization_code", "code": r["auth_code"], "client_id": client_id}, form=True)
    if st != 200:
        raise HaError(f"token exchange failed {st}")
    access = tok["access_token"]
    hdr = {"Authorization": "Bearer " + access}
    for step, body in (("core_config", {}), ("analytics", {}), ("integration", {"client_id": client_id, "redirect_uri": client_id})):
        _http("POST", f"{b}/api/onboarding/{step}", body, hdr)

    async def _llat() -> str:
        import aiohttp

        async with aiohttp.ClientSession() as s:
            async with s.ws_connect(f"ws://127.0.0.1:{port}/api/websocket") as ws:
                await ws.receive_json()
                await ws.send_json({"type": "auth", "access_token": access})
                await ws.receive_json()
                await ws.send_json({"id": 1, "type": "auth/long_lived_access_token", "client_name": "iso-test", "lifespan": 30})
                m = await ws.receive_json()
                return m["result"]

    llat = asyncio.run(_llat())
    p = cfg / ".iso_token"
    p.write_text(llat, encoding="utf-8")
    os.chmod(p, 0o600)
