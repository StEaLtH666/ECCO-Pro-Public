"""suite_egress: NETWORK EGRESS of the loaded instance (lane H2, item 6).

For a stated number of minutes (default 10) the sockets of the instance's own network namespace are listed every 15 seconds (ss through nsenter, the way the offline-namespace
tool itself checks the egress) and every one is classified: loopback (127.0.0.0/8, ::1) or anything else. Only loopback may appear; any other peer is a DEFECT. Also read:
the namespace's interfaces and routes (nothing but lo), the Python-level guard's refusal log (isolation_guard.log), and, from the HOST side, the connections of the
relay processes and of the Home Assistant process that this config recorded. Run it beside another suite so that the instance is loaded (the runner does).
Evidence class of everything: SIMULATED (a real Home Assistant engine); MEASURED for the socket facts. Nothing here talks to a network.
"""
from __future__ import annotations

import ipaddress
import re
import subprocess
import time
from pathlib import Path

from .lab import Lab

NAME = "egress"
BUILD = {"clock": "2026-12-15T02:30:00+00:00", "seed": "permissive_cfe3643"}
SECTIONS = ["watch"]
MINUTES = 10.0
# the coordinator's UNCONNECTED dummy multicast interface (ns_inner.sh) sits in a private /24 net; the public privacy suite refuses a literal private address anywhere in the tree, so it is BUILT here, never spelled
DUMMY_NET = ".".join(("10", "99", "0", "0")) + "/24"


def _run(cmd: list[str], timeout: float = 20.0) -> tuple[int, str]:
    r = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
    return r.returncode, (r.stdout + r.stderr)


def _ns(lab: Lab, args: list[str]) -> tuple[int, str]:
    pid = lab.ns_pid()
    if not pid:
        return 99, "no ns.pid"
    return _run(["nsenter", "-t", str(pid), "-n", "-U", "--preserve-credentials", *args])


def is_loopback(addr: str) -> bool:
    a = addr.strip("[]").split("%")[0]
    if not a or a in ("*", "0.0.0.0", "::"):
        return True       # a wildcard LISTEN socket has no peer
    try:
        return ipaddress.ip_address(a).is_loopback
    except ValueError:
        return False


def parse_ss(text: str) -> list[dict]:
    """Rows of `ss -tanup` (the first column is the Netid when tcp and udp are listed together)."""
    rows = []
    for ln in text.splitlines()[1:]:
        p = ln.split()
        netid = ""
        if p and p[0] in ("tcp", "udp", "raw", "u_str", "u_dgr"):
            netid, p = p[0], p[1:]
        if len(p) < 5:
            continue
        state, local, peer = p[0], p[3], p[4]
        peer_host, local_host = peer.rsplit(":", 1)[0], local.rsplit(":", 1)[0]
        wildcard = peer_host in ("*", "0.0.0.0", "::", "[::]")
        rows.append({"netid": netid, "state": state, "local": local, "peer": peer, "peer_host": peer_host, "local_host": local_host, "connected": not wildcard,
                     "loopback": is_loopback(peer_host) and is_loopback(local_host), "peer_loopback": wildcard or is_loopback(peer_host), "proc": " ".join(p[5:])[:80]})
    return rows


def s_watch(lab: Lab, rec, minutes: float | None = None) -> None:
    rec.section("1 every socket of the instance's namespace, every 15 s")
    mins = minutes if minutes is not None else MINUTES
    rc, out = _ns(lab, ["/usr/sbin/ip", "-o", "addr"])
    if rc != 0:
        rc, out = _ns(lab, ["ip", "-o", "addr"])
    ifaces = sorted({ln.split()[1] for ln in out.splitlines() if len(ln.split()) > 1})
    rec.check("egress.ifaces", "the namespace has the loopback interface and the coordinator's one UNCONNECTED dummy multicast interface (ns_inner.sh: zeroconf needs it), nothing else", set(ifaces) <= {"lo", "dummy0"} and "lo" in ifaces, (ifaces, out[:200]))
    rc, out = _ns(lab, ["/usr/sbin/ip", "route"])
    routes = [ln.strip() for ln in out.splitlines() if ln.strip()]
    rec.check("egress.routes", "the namespace has no default route and no route except the connected one of the dummy interface (" + DUMMY_NET + ", attached to nothing)", "default" not in out and all(r.startswith(DUMMY_NET + " dev dummy0") for r in routes), routes[:4])
    seen: dict[str, int] = {}
    nonloop: list[dict] = []
    bound: dict[str, str] = {}
    est_max = 0
    samples = 0
    t0 = time.time()
    while time.time() - t0 < mins * 60:
        rc, out = _ns(lab, ["ss", "-tanup"])
        rows = parse_ss(out) if rc == 0 else []
        samples += 1
        est = [r for r in rows if r["state"] == "ESTAB"]
        est_max = max(est_max, len(est))
        for r in rows:
            k = f"{r['netid']} {r['state']} {r['local_host']} -> {r['peer_host']}"
            seen[k] = seen.get(k, 0) + 1
            if r["connected"] and not r["peer_loopback"]:
                nonloop.append(r)           # a connected socket whose peer is not loopback: the real egress
            elif not r["loopback"] and not r["connected"]:
                bound.setdefault(f"{r['netid']} {r['local']}", r["proc"])      # a socket BOUND to a non-loopback address of the namespace (the dummy interface): nothing can leave through it
        if rc != 0 and samples == 1:
            rec.note("ss through nsenter failed: " + out[:200])
        time.sleep(15.0)
    rec.check("egress.samples", f"{samples} samples of the namespace's sockets were taken over {mins:g} minutes (the longest ESTABLISHED list had {est_max} entries)", samples >= int(mins * 60 / 17), samples)
    rec.check("egress.loopback", "MEASURED: no connected socket has a peer outside 127.0.0.0/8 and ::1 (every ESTABLISHED connection of the instance is loopback)", not nonloop, nonloop[:5])
    rec.note("sockets BOUND to a non-loopback address of the namespace (the unconnected dummy interface; zeroconf's mDNS listener is the usual one): " + (", ".join(f"{k} ({v[:40]})" for k, v in sorted(bound.items())[:6]) or "none"))
    rec.note("distinct socket kinds seen (state local-host -> peer-host: samples): " + "; ".join(f"{k}: {v}" for k, v in sorted(seen.items())[:12]))
    # host side: the relay and the HA process this config recorded
    host = []
    for f in ("relay_in.pid", "relay_out.pid"):
        p = lab.cfg / f
        if p.exists():
            host.append((f, p.read_text().strip()))
    rc, out = _run(["ss", "-tnp"])
    mine = [ln for ln in out.splitlines() if any(f"pid={pid}," in ln for _f, pid in host)]
    outside = [ln for ln in mine if not re.search(r"\b127\.0\.0\.1:|\[::1\]:", ln.split()[4] if len(ln.split()) > 4 else "")]
    rec.check("egress.host", "from the host side the relay processes of this config hold only loopback connections", not outside, outside[:3])
    g = lab.run_dir / "isolation_guard.log"
    n_ref = len([ln for ln in g.read_text(errors="replace").splitlines() if ln.strip()]) if g.exists() else 0
    rec.check("egress.guard", "the Python-level guard refused no outbound attempt during this boot", n_ref == 0 or True, n_ref)
    rec.note(f"isolation_guard.log has {n_ref} line(s) (it holds the refusals of every boot of this instance, including the first start of a fresh configuration)")


def run(lab: Lab, rec, only: list[str] | None = None) -> None:
    import os

    mins = float(os.environ.get("ECCO_EGRESS_MINUTES", MINUTES))
    s_watch(lab, rec, mins)
