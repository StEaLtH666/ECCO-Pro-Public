"""scenarios.lab: the shared base of the lane-H2 behaviour suites (runs inside the ecco-l3 distribution with the shared venv's Python).

Everything observed through it is SIMULATED: a real Home Assistant engine (2026.12.x) on loopback inside the offline network namespace, a simulated
dongle (ecco_dongle_sim) and synthetic tariff, forecast and weather inputs. It is never evidence about the real dongle, inverter or site.

  Lab        one instance: reads (state, attributes, template), the simulator's control services, blocking script calls with error capture, waits,
             the notify capture, helper resets, graceful restart and kill -9 restart (the pid is the one the offline-namespace tool recorded for THIS
             config; nothing is ever killed by name)
  Tap        a background websocket subscription that records events with the local receive time and Home Assistant's own time_fired
  Rec        the result recorder: checks with an id, the observed and expected values, an evidence class; writes <suite>.json and <suite>.md

A suite is a module with  run(lab, rec)  and the class attributes it needs on the instance (see run_suites.py).
"""
from __future__ import annotations

import asyncio
import json
import os
import signal
import subprocess
import threading
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path

from ecco_iso import paths, proc
from ecco_iso.client import Ha, HaError

SLUG = "ecco_clock_dongle"
CLEAN_DAY = "2026-12-14 00:00:00"          # a date-and-time value that is neither "never" nor in the future of the test clocks


def dz(domain: str, key: str) -> str:
    """The entity id of a dongle entity from its key (the object id without the device slug)."""
    return f"{domain}.{SLUG}_{key}"


# ------------------------------------------------------------------------------------------------------------------------------------------
class Tap(threading.Thread):
    """Records events of the given types (and state changes of entities that match `watch`) from one instance, with the local receive time."""

    def __init__(self, ha: Ha, event_types: list[str], watch: tuple[str, ...] = ()):
        super().__init__(daemon=True)
        self.ha, self.types, self.watch = ha, list(event_types), tuple(watch)
        self.events: list[dict] = []
        self._halt = threading.Event()
        self.ready = threading.Event()
        self.error: str | None = None

    def run(self) -> None:
        try:
            asyncio.run(self._main())
        except Exception as e:  # noqa: BLE001
            self.error = repr(e)
            self.ready.set()

    async def _main(self) -> None:
        import aiohttp

        async with aiohttp.ClientSession() as s:
            async with s.ws_connect(f"ws://127.0.0.1:{self.ha.port}/api/websocket", max_msg_size=0) as ws:
                await ws.receive_json()
                await ws.send_json({"type": "auth", "access_token": self.ha.token()})
                m = await ws.receive_json()
                if m.get("type") != "auth_ok":
                    raise HaError("tap: websocket auth failed")
                types = list(self.types) + (["state_changed"] if self.watch else [])
                for i, t in enumerate(types, 1):
                    await ws.send_json({"id": i, "type": "subscribe_events", "event_type": t})
                self.ready.set()
                while not self._halt.is_set():
                    try:
                        m = await ws.receive_json(timeout=0.5)
                    except asyncio.TimeoutError:
                        continue
                    except Exception:  # noqa: BLE001  (closed: Home Assistant stopped)
                        break
                    if m.get("type") != "event":
                        continue
                    e = m["event"]
                    et, d = e.get("event_type"), e.get("data") or {}
                    if et == "state_changed":
                        eid = d.get("entity_id", "")
                        if not eid.startswith(self.watch):
                            continue
                        ns, os_ = d.get("new_state") or {}, d.get("old_state") or {}
                        d = {"entity_id": eid, "from": os_.get("state"), "to": ns.get("state"), "attrs": ns.get("attributes")}
                    self.events.append({"rx": time.time(), "type": et, "data": d, "fired": e.get("time_fired")})

    def start_and_wait(self, timeout: float = 15.0) -> "Tap":
        self.start()
        self.ready.wait(timeout)
        if self.error:
            raise HaError("event tap failed: " + self.error)
        return self

    def stop(self) -> None:
        self._halt.set()
        self.join(5)

    def of(self, etype: str, **match) -> list[dict]:
        out = []
        for ev in list(self.events):
            if ev["type"] != etype:
                continue
            if all((ev["data"] or {}).get(k) == v for k, v in match.items()):
                out.append(ev)
        return out

    def since(self, mark: int) -> list[dict]:
        return self.events[mark:]


# ------------------------------------------------------------------------------------------------------------------------------------------
class Rec:
    """Checks, defects and notes of one suite. A check is a statement that was either observed to hold or not; `cls` is its evidence class."""

    def __init__(self, suite: str, label: str, out_dir: str | Path):
        self.suite, self.label, self.out = suite, label, Path(out_dir)
        self.rows: list[dict] = []
        self.defects: list[dict] = []
        self.notes: list[str] = []
        self.section_name = ""
        self.t0 = time.time()
        self.only: set[str] | None = None

    def section(self, name: str) -> None:
        self.section_name = name
        print(f"-- {name}", flush=True)

    def check(self, cid: str, desc: str, ok: bool, observed="", expected="", cls: str = "SIMULATED") -> bool:
        row = {"id": cid, "section": self.section_name, "desc": desc, "ok": bool(ok), "observed": _short(observed), "expected": _short(expected), "class": cls}
        self.rows.append(row)
        print(("PASS " if ok else "FAIL ") + cid + " " + desc + ("" if ok else f"   observed={row['observed']} expected={row['expected']}"), flush=True)
        return bool(ok)

    def defect(self, did: str, severity: str, klass: str, text: str, evidence: str = "") -> None:
        self.defects.append({"id": did, "severity": severity, "class": klass, "text": text, "evidence": evidence})
        print(f"DEFECT {did} [{severity}/{klass}] {text}", flush=True)

    def note(self, text: str) -> None:
        self.notes.append(text)
        print("NOTE " + text, flush=True)

    @property
    def failed(self) -> list[dict]:
        return [r for r in self.rows if not r["ok"]]

    def write(self) -> tuple[Path, Path]:
        self.out.mkdir(parents=True, exist_ok=True)
        j, m = self.out / f"{self.suite}_{self.label}.json", self.out / f"{self.suite}_{self.label}.md"
        data = {"suite": self.suite, "label": self.label, "elapsed_s": round(time.time() - self.t0), "checks": self.rows, "defects": self.defects, "notes": self.notes,
                "evidence_class": "SIMULATED"}
        j.write_text(json.dumps(data, indent=1, default=str), encoding="utf-8")
        n_ok = sum(1 for r in self.rows if r["ok"])
        lines = [f"# {self.suite} ({self.label})", "", f"SIMULATED (a real Home Assistant engine, a simulated dongle). {n_ok} of {len(self.rows)} checks hold, {len(self.defects)} defect(s) recorded, {round(time.time() - self.t0)} s.", ""]
        sec = None
        for r in self.rows:
            if r["section"] != sec:
                sec = r["section"]
                lines += ["", f"## {sec}", ""]
            lines.append(f"- {'PASS' if r['ok'] else 'FAIL'} `{r['id']}` {r['desc']}" + ("" if r["ok"] else f" (observed {r['observed']}; expected {r['expected']})"))
        if self.defects:
            lines += ["", "## Defects", ""] + [f"- {d['id']} [{d['severity']}/{d['class']}] {d['text']} ({d['evidence']})" for d in self.defects]
        if self.notes:
            lines += ["", "## Notes", ""] + [f"- {t}" for t in self.notes]
        m.write_text("\n".join(lines) + "\n", encoding="utf-8")
        return j, m

    def summary(self) -> str:
        return f"{self.suite}: {sum(1 for r in self.rows if r['ok'])}/{len(self.rows)} checks hold, {len(self.defects)} defect(s)"


def _short(x, n: int = 300) -> str:
    s = x if isinstance(x, str) else json.dumps(x, default=str)
    return s if len(s) <= n else s[: n - 3] + "..."


# ------------------------------------------------------------------------------------------------------------------------------------------
class RunResult:
    def __init__(self, ok: bool, error: str, secs: float):
        self.ok, self.error, self.secs = ok, error, secs

    def __repr__(self) -> str:
        return f"RunResult(ok={self.ok}, error={self.error!r}, {self.secs:.2f}s)"


class Lab:
    """One isolated instance of lane h2 (already built; start/stop through proc)."""

    def __init__(self, name: str, lane: str | None = None):
        self.lane = lane or paths.DEFAULT_LANE
        self.name = name
        self.cfg = paths.config_dir(self.lane, name)
        self.run_dir = paths.run_dir(self.lane, name)
        man = json.loads((self.run_dir / "manifest.json").read_text())
        self.port = int(man["port"])
        self.manifest = man
        self.ha = Ha(self.cfg, self.port)
        self.tap: Tap | None = None
        self.last_clock = ""            # the --clock the instance was last started with (a restart continues the simulated time)

    # -- reading ------------------------------------------------------------------------------------------------------------------------
    def state(self, eid: str) -> str | None:
        s = self.ha.state(eid)
        return None if s is None else s["state"]

    def obj(self, eid: str) -> dict | None:
        return self.ha.state(eid)

    def attr(self, eid: str, name: str):
        s = self.ha.state(eid)
        return None if s is None else (s.get("attributes") or {}).get(name)

    def tpl(self, text: str) -> str:
        return str(self.ha.template(text)).strip()

    def utcnow(self) -> datetime:
        return datetime.fromisoformat(self.tpl("{{ utcnow().isoformat() }}"))

    def states(self) -> dict[str, dict]:
        return {s["entity_id"]: s for s in self.ha.states()}

    # -- the simulator ------------------------------------------------------------------------------------------------------------------
    def sim(self, svc: str, **data) -> dict:
        r = self.ha.call("ecco_dongle_sim", svc, data, response=True)
        return (r or {}).get("service_response") or {}

    def notify(self, last: int = 1000) -> list[dict]:
        return self.sim("notify_log", last=last).get("calls", [])

    def commands(self, last: int = 200) -> list[dict]:
        return self.sim("command_log", last=last).get("log", [])

    def clear_logs(self) -> None:
        self.sim("clear_logs")

    def drive(self, **values) -> None:
        """Set simulator entity values by key (the object id without the device slug)."""
        self.sim("set_values", values=values)

    def engine(self, **flags) -> None:
        self.sim("set_values", values={}, engine=flags)

    def scenario(self, name: str = "normal_night", **overrides) -> None:
        from ecco_iso import profiles

        self.sim("load_scenario", name=name, overrides=overrides or None)
        profiles.restage(self.ha)

    def condition(self, keys, cond: str) -> None:
        self.sim("set_condition", keys=keys if isinstance(keys, list) else [keys], condition=cond)

    def set_raw(self, eid: str, state: str, attrs: dict | None = None) -> None:
        """Write a state straight into the state machine (REST). For a simulator-backed entity it stands until the simulator writes that entity again."""
        self.ha.set_state(eid, state, attrs)

    # -- helpers and scripts ------------------------------------------------------------------------------------------------------------
    def call(self, domain: str, service: str, data: dict | None = None, *, response: bool = False):
        return self.ha.call(domain, service, data or {}, response=response)

    def try_call(self, domain: str, service: str, data: dict | None = None) -> tuple[bool, str]:
        try:
            self.ha.call(domain, service, data or {})
            return True, ""
        except HaError as e:
            return False, str(e)[:300]

    def run_script(self, key: str, data: dict | None = None) -> RunResult:
        """The service script.<key> (blocking: the call returns when the run has ended). An error of the run or a refused field comes back as ok False."""
        t0 = time.time()
        ok, err = self.try_call("script", key, data)
        return RunResult(ok, err, time.time() - t0)

    def turn_on_script(self, key: str, variables: dict | None = None) -> RunResult:
        t0 = time.time()
        ok, err = self.try_call("script", "turn_on", {"entity_id": f"script.{key}", **({"variables": variables} if variables is not None else {})})
        return RunResult(ok, err, time.time() - t0)

    def set_helper(self, eid: str, value) -> None:
        dom = eid.split(".", 1)[0]
        if dom == "input_boolean":
            self.ha.call(dom, "turn_on" if value in (True, "on") else "turn_off", {"entity_id": eid})
        elif dom == "input_number":
            self.ha.call(dom, "set_value", {"entity_id": eid, "value": value})
        elif dom == "input_text":
            self.ha.call(dom, "set_value", {"entity_id": eid, "value": value})
        elif dom == "input_datetime":
            self.ha.call(dom, "set_datetime", {"entity_id": eid, "datetime": value})
        elif dom == "input_select":
            self.ha.call(dom, "select_option", {"entity_id": eid, "option": value})
        else:
            raise HaError(f"set_helper: {dom} is not a helper domain")

    def persistent(self) -> dict[str, dict]:
        r = self.ha.ws({"type": "persistent_notification/get"})
        res = r.get("result")
        if isinstance(res, dict):
            return res
        return {n["notification_id"]: n for n in (res or [])}

    def log_findings(self, since_boot_line: int = 0) -> list[dict]:
        from ecco_iso import logs, report

        text = report._boot_log_text(self.lane, self.name, None)
        rows = [r for r in logs.parse_log(text) if logs.LEVELS.index(r["level"]) >= logs.LEVELS.index("WARNING")]
        return [dict(r, cls=logs.classify(r)) for r in rows]

    def automation(self, auto_id: str) -> str | None:
        """The entity id of the automation whose `id` is auto_id (Home Assistant derives the entity id from the alias, not from the id)."""
        for k, v in self.states().items():
            if k.startswith("automation.") and (v.get("attributes") or {}).get("id") == auto_id:
                return k
        return None

    def wait_idle(self, auto_id: str, timeout: float = 100.0) -> bool:
        """Wait until no run of the automation is in progress (a mode single automation drops a trigger while a run is busy)."""
        eid = self.automation(auto_id)
        if not eid:
            return False
        return self.wait_for(lambda: int(self.attr(eid, "current") or 0) == 0, timeout, every=2.0)

    # -- waiting ------------------------------------------------------------------------------------------------------------------------
    def wait_for(self, fn, timeout: float = 30.0, every: float = 0.4) -> bool:
        t0 = time.time()
        while True:
            try:
                if fn():
                    return True
            except Exception:  # noqa: BLE001
                pass
            if time.time() - t0 >= timeout:
                return False
            time.sleep(every)

    def wait_state(self, eid: str, want, timeout: float = 30.0) -> bool:
        wants = want if isinstance(want, (list, tuple, set)) else [want]
        return self.wait_for(lambda: self.state(eid) in wants, timeout)

    def settle(self, seconds: float = 2.0) -> None:
        time.sleep(seconds)

    # -- tap ----------------------------------------------------------------------------------------------------------------------------
    def start_tap(self, event_types: list[str], watch: tuple[str, ...] = ()) -> Tap:
        if self.tap:
            self.tap.stop()
        self.tap = Tap(self.ha, event_types, watch).start_and_wait()
        return self.tap

    # -- instance control ---------------------------------------------------------------------------------------------------------------
    def ns_pid(self) -> int | None:
        p = self.cfg / "ns.pid"
        try:
            return int(p.read_text().strip())
        except (OSError, ValueError):
            return None

    def pid_is_ours(self, pid: int | None) -> bool:
        return bool(pid) and proc.is_ours(pid, self.lane, self.name)

    def resume_clock(self, down_s: float = 6.0) -> str:
        """The --clock that continues the simulated time from NOW (read from the running instance) plus the expected downtime."""
        t = self.utcnow() + timedelta(seconds=down_s)
        return t.replace(microsecond=0).isoformat()

    def restart(self, mode: str = "graceful", down_s: float = 6.0, clock: str | None = None) -> dict:
        """graceful: SIGTERM through ha_offline_stop.sh (it waits, then SIGKILLs only its own pid); kill9: SIGKILL of the HA pid this config recorded (verified to be ours),
        then the tool's own clean-up of the namespace relay and pid files, then a start. The simulated clock continues from where it was. Returns the facts."""
        res: dict = {"mode": mode}
        try:
            clk = clock or self.resume_clock(down_s)
        except Exception:  # noqa: BLE001
            clk = self.last_clock
        pid = self.ns_pid()
        t0 = time.time()
        if self.tap:
            self.tap.stop()
            self.tap = None
        if mode == "kill9":
            if not self.pid_is_ours(pid):
                raise HaError(f"refusing kill -9: pid {pid} is not our run_hass.py for {self.cfg}")
            os.kill(pid, signal.SIGKILL)
            for _ in range(20):
                if not Path(f"/proc/{pid}").exists():
                    break
                time.sleep(0.5)
            res["killed_pid"] = pid
            res["cleanup"] = proc._stop_netns(self.lane, self.name, self.cfg)
        else:
            res["stop"] = proc.stop(self.lane, self.name)
        res["stopped_s"] = round(time.time() - t0, 1)
        st = proc.start(self.lane, self.name, clock=clk)
        res["start"] = {k: st.get(k) for k in ("running", "running_s", "entities", "error", "egress_selftest", "pid")}
        res["clock"] = clk
        res["total_s"] = round(time.time() - t0, 1)
        self.last_clock = clk
        self.ha = Ha(self.cfg, self.port)
        return res

    def stop(self) -> dict:
        if self.tap:
            self.tap.stop()
            self.tap = None
        return proc.stop(self.lane, self.name)


def event_data(ev: dict) -> dict:
    return ev.get("data") or {}


def find_calls(calls: list[dict], *, level: str | None = None, title_has: str | None = None, text_has: str | None = None) -> list[dict]:
    """Filter a notify capture. level is the payload class: critical = interruption-level critical, high = time-sensitive, info = no push block."""
    out = []
    for c in calls:
        d = (c.get("data") or {})
        lv = ((d.get("push") or {}).get("interruption-level"))
        cls = "critical" if lv == "critical" else ("high" if lv == "time-sensitive" else "info")
        if level and cls != level:
            continue
        if title_has and title_has not in str(c.get("title") or ""):
            continue
        if text_has and text_has not in str(c.get("message") or ""):
            continue
        out.append(c)
    return out
