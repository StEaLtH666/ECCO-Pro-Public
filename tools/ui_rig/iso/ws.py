"""One or several websocket commands against the isolated instance (loopback only). The token is read from the instance's config and never printed.

usage (inside WSL, with the instance's venv): ws.py <port> <config_dir> <json-file>
The file holds one command or a list of commands; one JSON line per result is printed (truncated). A command may carry "_print": a python expression over `r` (the result).
"""
import asyncio
import json
import sys

import aiohttp


async def main(port, cfg, path):
    import os
    if os.environ.get("ISO_USER"):          # act as the non-administrator test user (iso/make_user.sh)
        tok = json.load(open(f"{cfg}/.iso_user_tokens.json", encoding="utf-8"))["access_token"]
    else:
        tok = open(f"{cfg}/.iso_token", encoding="utf-8").read().strip()
    cmds = json.load(open(path, encoding="utf-8"))
    if isinstance(cmds, dict):
        cmds = [cmds]
    async with aiohttp.ClientSession() as s:
        async with s.ws_connect(f"ws://127.0.0.1:{port}/api/websocket", max_msg_size=0) as ws:
            await ws.receive_json()
            await ws.send_json({"type": "auth", "access_token": tok})
            m = await ws.receive_json()
            if m.get("type") != "auth_ok":
                raise SystemExit("auth failed")
            for i, c in enumerate(cmds, 1):
                c = dict(c)
                keep = c.pop("_print", None)
                c["id"] = i
                await ws.send_json(c)
                while True:
                    r = await ws.receive_json(timeout=120)
                    if r.get("id") == i:
                        break
                if keep:
                    out = eval(keep, {"r": r.get("result"), "len": len, "sorted": sorted, "min": min, "max": max, "sum": sum, "list": list, "dict": dict, "str": str})  # noqa: S307 (own test expressions)
                else:
                    out = r
                print(json.dumps(out, default=str)[:6000])


asyncio.run(main(int(sys.argv[1]), sys.argv[2], sys.argv[3]))
