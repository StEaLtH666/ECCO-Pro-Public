"""Start, stop and restart ONE isolated instance, by pid file only.

Rules: the pid file is the only handle; stop refuses a pid whose command line is not our run_hass.py for THIS config directory;
no name-based killing; SIGTERM first (Home Assistant stops gracefully and writes its restore state), a longer wait, and a
SIGKILL ONLY of that same verified pid if it is still alive after the wait.
"""
from __future__ import annotations

import os
import signal
import json
import subprocess
import sys
import time
from pathlib import Path

from . import paths
from .client import Ha, onboard


def _pidfile(lane: str, name: str) -> Path:
    return paths.run_dir(lane, name) / "pid"


def read_pid(lane: str, name: str) -> int | None:
    p = _pidfile(lane, name)
    if not p.exists():
        return None
    try:
        return int(p.read_text().strip())
    except ValueError:
        return None


def _cmdline(pid: int) -> str:
    try:
        return Path(f"/proc/{pid}/cmdline").read_bytes().replace(b"\0", b" ").decode(errors="replace")
    except OSError:
        return ""


def is_ours(pid: int, lane: str, name: str) -> bool:
    c = _cmdline(pid)
    return "run_hass.py" in c and str(paths.config_dir(lane, name)) in c


def alive(lane: str, name: str) -> bool:
    pid = read_pid(lane, name)
    return bool(pid) and is_ours(pid, lane, name)


def _rotate(cfg: Path, run: Path) -> int:
    """Keep the logs of every boot: run/boot<N>.log (Home Assistant's own log) and run/boot<N>.stdout.log."""
    n = 1
    while (run / f"boot{n}.log").exists() or (run / f"boot{n}.stdout.log").exists():
        n += 1
    cur_log, cur_out = cfg / "home-assistant.log", run / "stdout.log"
    if cur_log.exists():
        cur_log.rename(run / f"boot{n}.log")
    if cur_out.exists():
        cur_out.rename(run / f"boot{n}.stdout.log")
    return n


NETNS_START = paths.ISO_HOME / "tools" / "ha_offline_start.sh"       # coordinator-owned, read and run only: Home Assistant inside `unshare -rn` (loopback only)
NETNS_STOP = paths.ISO_HOME / "tools" / "ha_offline_stop.sh"


def use_netns(lane: str, name: str) -> bool:
    """The kernel-level isolation route is the DEFAULT: `build` writes the marker unless `--no-netns`; ECCO_ISO_NETNS=1 forces it, ECCO_ISO_NETNS=0 forces the Python guard."""
    env = os.environ.get("ECCO_ISO_NETNS")
    if env in ("0", "1"):
        return env == "1"
    return (paths.instance_dir(lane, name) / ".netns").exists()


def netns_command(cfg: Path, port: int, clock: str = "") -> list:
    """The command that starts Home Assistant in the offline namespace (the egress self-test inside the script refuses to start when a public address is reachable)."""
    cmd = ["/bin/bash", str(NETNS_START), str(cfg), str(port)]
    if clock:
        cmd += ["--clock", clock]
    return cmd


def start(lane: str, name: str, *, clock: str = "", extra_pythonpath: str = "", wait: bool = True, timeout: float = 240.0,
          settle_s: float = 6.0) -> dict:
    cfg, run = paths.config_dir(lane, name), paths.run_dir(lane, name)
    paths.assert_writable(cfg, lane)
    if alive(lane, name):
        raise SystemExit(f"{name} is already running (pid {read_pid(lane, name)})")
    if not (cfg / "configuration.yaml").exists():
        raise SystemExit("no configuration: run build first")
    import json

    port = json.loads((run / "manifest.json").read_text())["port"]
    first = not (cfg / ".iso_token").exists()
    _rotate(cfg, run)
    if use_netns(lane, name):
        return _start_netns(lane, name, cfg, run, port, first, clock=clock, wait=wait, timeout=timeout, settle_s=settle_s)
    env = dict(os.environ)
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    env["ECCO_ISO_GUARD_LOG"] = str(run / "isolation_guard.log")
    env["PYTHONPYCACHEPREFIX"] = str(paths.lane_dir(lane) / "pycache")
    if extra_pythonpath:
        env["PYTHONPATH"] = extra_pythonpath + (":" + env["PYTHONPATH"] if env.get("PYTHONPATH") else "")
    st = subprocess.run([str(paths.VENV_PY), str(paths.RUN_HASS), str(cfg), "--guard-selftest"], capture_output=True, text=True, env=env, timeout=60)
    if st.returncode != 0:
        return {"error": "egress guard self-test FAILED: Home Assistant is not started", "selftest": (st.stdout or st.stderr)[-400:]}
    cmd = [str(paths.VENV_PY), str(paths.RUN_HASS), str(cfg)]
    if clock:
        cmd += ["--clock", clock]
    out = open(run / "stdout.log", "ab")
    t0 = time.time()
    p = subprocess.Popen(cmd, stdout=out, stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL, cwd=str(paths.ISO_HOME),
                         env=env, start_new_session=True)
    _pidfile(lane, name).write_text(str(p.pid))
    ha = Ha(cfg, port)
    res = {"pid": p.pid, "port": port, "first_boot": first, "clock": clock or None, "guard_selftest": json.loads(st.stdout.strip().splitlines()[-1])}
    if wait:
        deadline = t0 + timeout
        while time.time() < deadline and not ha.up():
            if p.poll() is not None:
                res["error"] = f"exited early with {p.returncode}"
                _pidfile(lane, name).unlink(missing_ok=True)
                return res
            time.sleep(1)
        res["http_up_s"] = round(time.time() - t0, 1)
        if first and ha.up():
            onboard(cfg, port)
            res["onboarded"] = True
        res["running"] = ha.wait_running(max(5.0, deadline - time.time()))
        if res["running"]:
            res["post_start"] = post_start(ha, first)
        res["running_s"] = round(time.time() - t0, 1)
        if res["running"]:
            res["entities"] = ha.wait_settled(settle_s, timeout=120)
            res["settled_s"] = round(time.time() - t0, 1)
    return res


def _instance_tz(run: Path) -> str:
    try:
        return str(json.loads((run / "manifest.json").read_text(encoding="utf-8")).get("time_zone") or "")
    except (OSError, ValueError):
        return ""


def _start_netns(lane: str, name: str, cfg: Path, run: Path, port: int, first: bool, *, clock: str, wait: bool, timeout: float, settle_s: float) -> dict:
    """Start through the coordinator's offline-namespace tool. The tool itself refuses to start when a public address is reachable from the namespace and checks
    the egress again from INSIDE the running instance's namespace (and stops the instance when it is open). The result of those checks is returned."""
    env = dict(os.environ)
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    tz = _instance_tz(run)
    if tz:
        env["TZ"] = tz            # lane H2 round 2: Home Assistant OS runs the core with TZ = the configured zone; as_timestamp() of a NAIVE local text uses the PROCESS zone, so without it every summer time clock read one hour off (the time trust read UNTRUSTED, skew -3599 s)
    t0 = time.time()
    r = subprocess.run(netns_command(cfg, port, clock), capture_output=True, text=True, env=env, cwd=str(paths.ISO_HOME), timeout=timeout + 60)
    out = (r.stdout + r.stderr).strip()
    res = {"mode": "netns", "port": port, "first_boot": first, "clock": clock or None, "start_rc": r.returncode, "start_tool_output": out[-900:],
           "egress_selftest": "closed" if ("egress closed" in out and "EGRESS" not in out.replace("egress closed", "")) else "NOT CONFIRMED"}
    if r.returncode != 0 or "instance up on" not in out:
        res["error"] = "the offline-namespace start did not succeed (nothing runs, or the tool stopped it): see start_tool_output"
        return res
    nspid = (cfg / "ns.pid").read_text().strip() if (cfg / "ns.pid").exists() else ""
    if nspid:
        _pidfile(lane, name).write_text(nspid)
    ha = Ha(cfg, port)
    res["pid"] = int(nspid) if nspid.isdigit() else None
    if wait:
        if first and ha.up():
            onboard(cfg, port)
            res["onboarded"] = True
        res["running"] = ha.wait_running(max(5.0, t0 + timeout - time.time()))
        if res["running"]:
            res["post_start"] = post_start(ha, first)
            res["entities"] = ha.wait_settled(settle_s, timeout=120)
        res["running_s"] = round(time.time() - t0, 1)
    return res


def _stop_netns(lane: str, name: str, cfg: Path) -> dict:
    r = subprocess.run(["/bin/bash", str(NETNS_STOP), str(cfg)], capture_output=True, text=True, timeout=120)
    _pidfile(lane, name).unlink(missing_ok=True)
    return {"stopped": r.returncode == 0, "how": "ha_offline_stop.sh (pids recorded by this config only)", "output": (r.stdout + r.stderr).strip()[-400:]}


USER_FLOW_COMPONENTS = ("ecco_intelligence",)      # custom components with one confirm step: the harness creates their config entry after every start that lacks it


NETWORK_ENTRIES = ("google_translate", "radio_browser", "shopping_list", "met", "marketplace", "analytics")


def post_start(ha: Ha, first: bool) -> dict:
    """Run after every start that reached RUNNING.
    * http/config/promote: Home Assistant 2026.12 migrates the YAML http block into a PENDING stored config and, unless it is confirmed, reverts
      to the stable (default, all-interface) config and restarts after 5 minutes. The pending config here is the loopback one: confirm it, so
      neither the restart nor the default config can ever happen.
    * the default onboarding integrations and the system clients that reach the internet are removed / disabled (the isolation guard in
      run_hass.py refuses their connections in any case).
    """
    out: dict = {}
    try:
        r = ha.ws({"type": "http/config/promote"})
        out["http_promote"] = "ok" if r.get("success") else (r.get("error") or {}).get("code", "refused")
    except Exception as e:  # noqa: BLE001
        out["http_promote"] = f"error {type(e).__name__}"
    try:
        entries = ha.ws({"type": "config_entries/get"}).get("result", [])
        done = []
        for e in entries:
            if e.get("domain") in NETWORK_ENTRIES and not e.get("disabled_by"):
                if e["domain"] in ("marketplace", "analytics"):
                    r = ha.ws({"type": "config_entries/disable", "entry_id": e["entry_id"], "disabled_by": "user"})
                else:
                    r = ha.delete_entry(e["entry_id"])
                done.append(f"{e['domain']}:{'ok' if (r if isinstance(r, bool) else r.get('success')) else 'failed'}")
        out["network_entries_handled"] = done
    except Exception as e:  # noqa: BLE001
        out["network_entries_handled"] = f"error {type(e).__name__}"
    try:
        have = {d.name for d in (ha.cfg / "custom_components").iterdir() if d.is_dir()} if (ha.cfg / "custom_components").is_dir() else set()
        entries = [ha.ensure_config_entry(c) for c in USER_FLOW_COMPONENTS if c in have]
        if entries:
            out["config_entries_created"] = entries
    except Exception as e:  # noqa: BLE001
        out["config_entries_created"] = f"error {type(e).__name__}"
    return out


def stop(lane: str, name: str, *, term_wait: float = 60.0, kill_after: float = 90.0) -> dict:
    pid = read_pid(lane, name)
    if not pid:
        return {"stopped": False, "why": "no pid file"}
    if use_netns(lane, name) and (paths.config_dir(lane, name) / "ns.pid").exists():
        return _stop_netns(lane, name, paths.config_dir(lane, name))
    if not Path(f"/proc/{pid}").exists():
        _pidfile(lane, name).unlink(missing_ok=True)
        return {"stopped": True, "why": "process already gone"}
    if not is_ours(pid, lane, name):
        return {"stopped": False, "why": f"pid {pid} is not our run_hass.py for this config: not touched"}
    os.kill(pid, signal.SIGTERM)
    t0 = time.time()
    while time.time() - t0 < kill_after:
        if not Path(f"/proc/{pid}").exists():
            _pidfile(lane, name).unlink(missing_ok=True)
            return {"stopped": True, "how": "SIGTERM", "after_s": round(time.time() - t0, 1)}
        time.sleep(1)
    if is_ours(pid, lane, name):
        os.kill(pid, signal.SIGKILL)
        time.sleep(2)
    _pidfile(lane, name).unlink(missing_ok=True)
    return {"stopped": True, "how": "SIGKILL after %ss (graceful stop did not finish)" % kill_after}


def restart(lane: str, name: str, **kw) -> dict:
    s = stop(lane, name)
    if not s.get("stopped"):
        return {"stop": s, "error": "could not stop"}
    return {"stop": s, "start": start(lane, name, **kw)}


if __name__ == "__main__":  # pragma: no cover
    print("use cli.py", file=sys.stderr)
