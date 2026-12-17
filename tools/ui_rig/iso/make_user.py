"""Create (once) a NON-administrator user in the isolated instance and write its test tokens, so the render tool can open Production as the non-admin user and prove that the Geek
dashboard ("Require admin") is closed to it. SYNTHETIC / ISOLATED, loopback only. Run inside WSL with the instance's venv (iso/make_user.sh).

The user's password and its tokens are TEST credentials of the isolated instance: they are written to <config>/.iso_user_tokens.json (mode 600) and never printed.
usage: make_user.py <config_dir> <port>
"""
import asyncio
import json
import os
import secrets
import sys
import urllib.parse
import urllib.request

import aiohttp


def post(url, data, form=False, headers=None):
    h = dict(headers or {})
    body = urllib.parse.urlencode(data).encode() if form else json.dumps(data).encode()
    h["Content-Type"] = "application/x-www-form-urlencoded" if form else "application/json"
    req = urllib.request.Request(url, data=body, headers=h, method="POST")
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.loads(r.read())


async def admin_ws(port, token, cmds):
    out = []
    async with aiohttp.ClientSession() as s:
        async with s.ws_connect(f"ws://127.0.0.1:{port}/api/websocket") as ws:
            await ws.receive_json()
            await ws.send_json({"type": "auth", "access_token": token})
            if (await ws.receive_json()).get("type") != "auth_ok":
                raise SystemExit("admin token refused")
            for i, c in enumerate(cmds, 1):
                await ws.send_json({"id": i, **c})
                while True:
                    m = await ws.receive_json()
                    if m.get("id") == i:
                        out.append(m)
                        break
    return out


def main(cfg, port):
    path = os.path.join(cfg, ".iso_user_tokens.json")
    base = f"http://127.0.0.1:{port}"
    client_id = base + "/"
    admin = open(os.path.join(cfg, ".iso_token"), encoding="utf-8").read().strip()
    pw_path = os.path.join(cfg, ".iso_user_pw")
    if not os.path.exists(pw_path):
        pw = secrets.token_urlsafe(18)
        res = asyncio.run(admin_ws(int(port), admin, [{"type": "config/auth/create", "name": "Iso Non Admin", "group_ids": ["system-users"], "local_only": False}]))
        if not res[0].get("success"):
            raise SystemExit("could not create the user: " + str(res[0].get("error")))
        uid = res[0]["result"]["user"]["id"]
        res = asyncio.run(admin_ws(int(port), admin, [{"type": "config/auth_provider/homeassistant/create", "user_id": uid, "username": "isouser", "password": pw}]))
        if not res[0].get("success"):
            raise SystemExit("could not set the user's login: " + str(res[0].get("error")))
        with open(pw_path, "w", encoding="utf-8") as f:
            f.write(pw)
        os.chmod(pw_path, 0o600)
    pw = open(pw_path, encoding="utf-8").read().strip()
    flow = post(base + "/auth/login_flow", {"client_id": client_id, "handler": ["homeassistant", None], "redirect_uri": client_id})
    done = post(f"{base}/auth/login_flow/{flow['flow_id']}", {"client_id": client_id, "username": "isouser", "password": pw})
    if done.get("type") != "create_entry":
        raise SystemExit("login of the non-admin user failed: " + str(done.get("type")))
    tok = post(base + "/auth/token", {"grant_type": "authorization_code", "code": done["result"], "client_id": client_id}, form=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump({"access_token": tok["access_token"], "refresh_token": tok["refresh_token"], "expires_in": tok["expires_in"], "token_type": "Bearer", "issued_ms": None}, f)
    os.chmod(path, 0o600)
    print("non-admin user ready; tokens written to", path)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
