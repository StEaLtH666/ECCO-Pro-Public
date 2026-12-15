"""Launch the isolated Home Assistant, optionally on a shifted (ticking) clock.

usage: run_hass.py <config_dir> [--clock 2026-12-13T02:10:00+00:00]

SYNTHETIC / ISOLATED. The clock option shifts time.time() and datetime.now() by a constant offset so that the moment of a scenario
is 'now' at start; time still ticks in real time afterwards (time_machine tick=True). Same behaviour as the coordinator's
/home/ecco-l3/iso-ha/run_hass.py (the recipe this copy follows), kept here so the harness does not depend on a file it does not own.
"""
import sys

args = sys.argv[1:]
if not args:
    raise SystemExit("usage: run_hass.py <config_dir> [--clock ISO]")
cfg = args[0]
clock = None
if "--clock" in args:
    clock = args[args.index("--clock") + 1]

# ---- ISOLATION GUARD (found necessary on 14 Dec 2026): Home Assistant 2026.12 onboards with default integrations (radio_browser, google_translate,
# shopping_list) and system integrations (marketplace = a GitHub/HACS client, analytics, backup) that reach the internet, with no default_config at all.
# This guard refuses every non-loopback connect, send and host-name lookup inside the process and writes each distinct refusal to ECCO_ISO_GUARD_LOG,
# so that nothing can leave the instance and every attempt is on record. Residual: a c-ares (aiodns) lookup is native code and is not seen by this
# Python-level guard; the connection that would follow it is refused.
def _install_guard():
    import errno
    import ipaddress
    import os
    import socket
    import threading
    import time

    logfile = os.environ.get("ECCO_ISO_GUARD_LOG", "")
    lock, seen = threading.Lock(), {}

    def note(kind, target):
        key = (kind, str(target))
        with lock:
            first = key not in seen
            seen[key] = seen.get(key, 0) + 1
        if first and logfile:
            try:
                with open(logfile, "a", encoding="utf-8") as f:
                    f.write(f"{time.strftime('%Y-%m-%d %H:%M:%S')} REFUSED {kind} {target}\n")
            except OSError:
                pass

    def local(host):
        if host in ("", None, "localhost", "0.0.0.0", "::"):
            return True
        try:
            return ipaddress.ip_address(str(host).split("%")[0]).is_loopback
        except ValueError:
            return str(host).lower() == "localhost"

    o_connect, o_connect_ex, o_sendto, o_gai = socket.socket.connect, socket.socket.connect_ex, socket.socket.sendto, socket.getaddrinfo

    def connect(self, address):
        if self.family in (socket.AF_INET, socket.AF_INET6) and not local(address[0]):
            note("connect", address[:2])
            raise OSError(errno.ENETUNREACH, "ecco isolation guard: outbound connection refused")
        return o_connect(self, address)

    def connect_ex(self, address):
        if self.family in (socket.AF_INET, socket.AF_INET6) and not local(address[0]):
            note("connect", address[:2])
            return errno.ENETUNREACH
        return o_connect_ex(self, address)

    def sendto(self, data, *args):
        addr = args[-1] if args else None
        if self.family in (socket.AF_INET, socket.AF_INET6) and isinstance(addr, tuple) and not local(addr[0]):
            note("sendto", addr[:2])
            raise OSError(errno.ENETUNREACH, "ecco isolation guard: outbound datagram refused")
        return o_sendto(self, data, *args)

    def getaddrinfo(host, *a, **k):
        if host is not None and not local(host):
            try:
                ipaddress.ip_address(str(host).split("%")[0])      # a numeric address needs no lookup; connect() decides
            except ValueError:
                note("lookup", host)
                raise socket.gaierror(socket.EAI_NONAME, "ecco isolation guard: name lookup refused")
        return o_gai(host, *a, **k)

    socket.socket.connect, socket.socket.connect_ex, socket.socket.sendto, socket.getaddrinfo = connect, connect_ex, sendto, getaddrinfo

    try:  # c-ares lookups (aiodns) are native code: refuse the non-local names at the Python entry points
        import aiodns

        def deny(name):
            orig = getattr(aiodns.DNSResolver, name, None)
            if orig is None:
                return

            async def wrapper(self, host, *a, **k):
                if not local(host):
                    note("dns", host)
                    raise aiodns.error.DNSError(4, "ecco isolation guard: name lookup refused")
                return await orig(self, host, *a, **k)

            setattr(aiodns.DNSResolver, name, wrapper)

        for _n in ("gethostbyname", "getaddrinfo", "query", "query_dns", "search"):
            deny(_n)
    except Exception:  # noqa: BLE001
        pass


_install_guard()

if "--guard-selftest" in args:
    # the gate proc.start runs before every start: the guard must refuse a connect to a non-routable address and a name lookup, and must
    # NOT refuse loopback (a refused loopback connect to a closed port reaches the kernel, which answers ConnectionRefusedError)
    import json
    import socket

    res = {}
    try:
        socket.create_connection(("192.0.2.1", 9), timeout=1)
        res["public_connect"] = "NOT REFUSED"
    except OSError as e:
        res["public_connect"] = "refused" if "isolation guard" in str(e) else f"other error: {e}"
    try:
        socket.getaddrinfo("example.invalid", 80)
        res["name_lookup"] = "NOT REFUSED"
    except OSError as e:
        res["name_lookup"] = "refused" if "isolation guard" in str(e) else f"other error: {e}"
    try:
        socket.create_connection(("127.0.0.1", 9), timeout=1)
        res["loopback"] = "connected"
    except OSError as e:   # refused or timed out by the kernel/firewall = the guard let the loopback connect through
        res["loopback"] = "refused" if "isolation guard" in str(e) else "passed the guard"
    res["ok"] = res["public_connect"] == "refused" and res["name_lookup"] == "refused" and res["loopback"] in ("passed the guard", "connected")
    print(json.dumps(res))
    raise SystemExit(0 if res["ok"] else 1)

if clock:
    import datetime as dt

    import time_machine

    dest = dt.datetime.fromisoformat(clock)
    trav = time_machine.travel(dest, tick=True)
    trav.start()

# --skip-pip: Home Assistant must NEVER install requirements at run time (the shared venv is read-only for the lanes; a first boot without
# this flag tried to fetch two sdists from PyPI for assist_pipeline: nothing was installed, the build failed). --log-no-color: plain logs.
sys.argv = ["hass", "-c", cfg, "--skip-pip", "--log-no-color"]
from homeassistant.__main__ import main  # noqa: E402

raise SystemExit(main())
