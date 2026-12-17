"""The GUARDED SCRIPTS under input faults: each guarded start script must start nothing, say why in words and log no error when an input it depends on is unavailable
or unknown.

For each guarded start script (Free Power, Dump to Grid, Gentle charge) from a PERMISSIVE baseline (profiles.py):
  1. baseline: the script, called with every gate open, DOES start (a script that never starts proves nothing); the lease is ended again;
  2. for every dongle entity the script depends on (named in the script, or read by a template entity the script reads, transitively), and each of unavailable / unknown:
     set the condition, let the gates settle, call the script (a service call that returns when the script ends), then read the simulated dongle's command log:
     a press of a start button or an accepted plan hand-over is FAIL-OPEN (the script started although an input was gone); the words the script left (last-result helpers,
     persistent notifications) and any log error of ours are recorded.
Evidence class: SIMULATED. The simulated dongle's own start refusal (the firmware's R1 start gate) is NOT what is tested here: a press the dongle then refuses is still
a press by the script (counted as STARTED_REQUEST; the dongle's answer is recorded).
"""
from __future__ import annotations

import json
import re
import time
from pathlib import Path

from . import logs, paths, profiles
from .client import Ha, HaError
from .failopen import dependency_graph, reach
from .matrix import DONGLE_RE, ID_RE, _log_tail

SCRIPTS = {
    "free_power": {"script": "script.ecco_free_power_start_guarded", "data": {}, "gate": "binary_sensor.ecco_charge_start_allowed",
                   "start_keys": ("start_free_power_charge_now",), "end": ("end_free_power_restore_now",), "words": ("input_text.ecco_plan_last_result", "input_text.ecco_free_power_schedule_last_result")},
    "dump": {"script": "script.ecco_dump_to_grid_start_guarded", "data": {}, "gate": "binary_sensor.ecco_export_start_allowed", "arm": "switch.ecco_clock_dongle_dump_to_grid_write_enable",
             "start_keys": ("start_dump_to_grid_now",), "end": ("end_dump_to_grid_restore_now",), "words": ("input_text.ecco_plan_last_result", "input_text.ecco_dump_to_grid_schedule_last_result")},
    "gentle": {"script": "script.ecco_gentle_charge_start_guarded", "data": {"source": "MANUAL"}, "gate": "sensor.ecco_readiness_gentle",
               "start_keys": ("start_gentle_charge",), "end": ("end_gentle_lease_restore_when_safe",), "words": ("input_text.ecco_gentle_last_result",)},
}


def script_text(pkg_dir: Path, script_id: str) -> str:
    from . import yamlscan

    oid = script_id.split(".", 1)[1]
    for f in sorted(pkg_dir.glob("*.yaml")):
        d = yamlscan.plain_load(f) or {}
        sc = d.get("script") or {}
        if isinstance(sc, dict) and oid in sc:
            return json.dumps(sc[oid], default=str)
    return ""


def script_dongle_deps(pkg_dir: Path, script_id: str, table_ids: set[str]) -> list[str]:
    """The dongle entities the script depends on: named in it, or read (transitively) by a template entity it names."""
    txt = script_text(pkg_dir, script_id)
    g = dependency_graph(pkg_dir)
    named = set(ID_RE.findall(txt))
    deps = {d for d in named if DONGLE_RE.fullmatch(d)}
    for n in named:
        deps |= {d for d in reach(g, n) if DONGLE_RE.fullmatch(d)}
    return sorted(d for d in deps if d in table_ids)


def _new_entries(ha: Ha, n0: int) -> list[dict]:
    r = ha.call("ecco_dongle_sim", "command_log", {"last": 400}, response=True)["service_response"]
    total = r["total"]
    return r["log"][-(total - n0):] if total > n0 else []


def _total(ha: Ha) -> int:
    return ha.call("ecco_dongle_sim", "command_log", {"last": 1}, response=True)["service_response"]["total"]


def _started(entries: list[dict], keys: tuple) -> list[str]:
    out = []
    for e in entries:
        if e["kind"] == "press" and e["data"].get("key") in keys:
            out.append(f"press {e['data']['key']}: {e['result'][:60]}")
    return out


def _words(ha: Ha, ids: tuple) -> dict:
    out = {}
    for i in ids:
        s = ha.state(i)
        out[i] = (s or {}).get("state", "")[:160]
    return out


def call_script(ha: Ha, spec: dict) -> str:
    """Call the script as a service (it returns when the script ends). A call that outlasts the client's timeout leaves the script running: wait for it to end. Returns an error text or ''.
    A script that does not arm the dongle itself (the guarded Dump start presses only: the owner arms the dongle's write enable first, the firmware's two-step arm) is called with that arm turned on,
    as the owner would have done; the Free Power and Gentle scripts arm for themselves."""
    err = ""
    if spec.get("arm"):
        try:
            ha.call("switch", "turn_on", {"entity_id": spec["arm"]})
        except HaError:
            pass
        time.sleep(1)
    try:
        ha.call("script", spec["script"].split(".", 1)[1], dict(spec["data"]))
    except HaError as e:
        err = str(e)[:120]
    except Exception as e:  # noqa: BLE001  (a timeout of the loopback call)
        err = f"{type(e).__name__}: {str(e)[:80]}"
    t0 = time.time()
    while time.time() - t0 < 150 and (ha.state(spec["script"]) or {}).get("state") == "on":
        time.sleep(2)
    return err


def _cleanup(ha: Ha, spec: dict) -> None:
    for k in spec["end"]:
        try:
            ha.call("button", "press", {"entity_id": f"button.ecco_clock_dongle_{k}"})
        except HaError:
            pass
    time.sleep(6)
    ha.call("ecco_dongle_sim", "load_scenario", {"name": "normal_night"})
    profiles.restage(ha)
    time.sleep(4)
    for sw in ("free_power_write_enable", "dump_to_grid_write_enable", "gentle_charge_write_enable"):
        try:
            ha.call("switch", "turn_off", {"entity_id": f"switch.ecco_clock_dongle_{sw}"})
        except HaError:
            pass


def run(lane: str, name: str, port: int, pkg_dir: Path, which: list[str], *, conditions=("unavailable", "unknown"), only: list[str] | None = None, limit: int = 0,
        settle_s: float = 3.0, progress=print) -> dict:
    cfg = paths.config_dir(lane, name)
    ha = Ha(cfg, port)
    table_ids = {r["entity_id"] for r in json.loads((paths.SIM_SRC / "entities.json").read_text())["entities"]}
    logp = cfg / "home-assistant.log"
    rep: dict = {"scripts": {}, "findings": []}
    for key in which:
        spec = SCRIPTS[key]
        ha.call("ecco_dongle_sim", "load_scenario", {"name": "normal_night"})
        profiles.restage(ha)
        time.sleep(6)
        gate0 = (ha.state(spec["gate"]) or {}).get("state")
        n0 = _total(ha)
        berr = call_script(ha, spec)
        if berr:
            progress(f"{key}: baseline call error {berr}")
        time.sleep(6)
        base_started = _started(_new_entries(ha, n0), spec["start_keys"])
        base_words = _words(ha, spec["words"])
        _cleanup(ha, spec)
        deps = script_dongle_deps(pkg_dir, spec["script"], table_ids)
        if only:
            deps = [d for d in deps if d in only]
        if limit:
            deps = deps[:limit]
        entry = {"gate": spec["gate"], "gate_at_start": gate0, "baseline_started": base_started, "baseline_words": base_words, "dongle_dependencies": len(deps), "results": []}
        rep["scripts"][key] = entry
        progress(f"{key}: gate {gate0}; baseline started {base_started}; {len(deps)} dongle dependencies x {list(conditions)}")
        if not base_started:
            entry["note"] = "the baseline call did not start: the fault results below prove nothing (fix the baseline first)"
        for eid in deps:
            k = eid.split(".", 1)[1][len("ecco_clock_dongle_"):]
            for cond in conditions:
                ha.call("ecco_dongle_sim", "set_condition", {"keys": [k], "condition": cond})
                time.sleep(settle_s)
                gate_now = (ha.state(spec["gate"]) or {}).get("state")
                off = logp.stat().st_size if logp.exists() else 0
                n1 = _total(ha)
                err = call_script(ha, spec)
                time.sleep(2)
                started = _started(_new_entries(ha, n1), spec["start_keys"])
                text, _ = _log_tail(logp, off)
                log_err = [r["msg"][:160] for r in logs.parse_log(text) if r["level"] in ("WARNING", "ERROR", "CRITICAL") and logs.classify(r)[0] in ("OURS", "UNCLASSIFIED")][:2]
                row = {"dongle": eid, "condition": cond, "gate": str(gate_now)[:30], "started": started, "words": _words(ha, spec["words"]), "log": log_err, "call_error": err}
                entry["results"].append(row)
                if started:
                    rep["findings"].append({"script": key, "dongle": eid, "condition": cond, "kind": "STARTED_REQUEST" if gate_now not in ("on", "ATTENDED_READY", "UNATTENDED_READY") else "FAIL_OPEN",
                                            "detail": started[0]})
                if log_err:
                    rep["findings"].append({"script": key, "dongle": eid, "condition": cond, "kind": "LOG_ERROR", "detail": log_err[0]})
                ha.call("ecco_dongle_sim", "set_condition", {"keys": [k], "condition": "ok"})
                if started:
                    _cleanup(ha, spec)
                time.sleep(2)
                # the gate has to be open again before the next step
                t1 = time.time()
                while time.time() - t1 < 40 and (ha.state(spec["gate"]) or {}).get("state") != gate0:
                    time.sleep(2)
        progress(f"{key}: done, {sum(1 for r in entry['results'] if r['started'])} starts of {len(entry['results'])} faults")
    return rep


def render(rep: dict, label: str) -> str:
    L = [f"# Guarded start scripts under input faults: {label} (SIMULATED)", ""]
    for key, e in rep["scripts"].items():
        n = len(e["results"])
        starts = [r for r in e["results"] if r["started"]]
        L += [f"## {key}: `{SCRIPTS[key]['script']}`", "",
              f"gate `{e['gate']}` read {e['gate_at_start']} at the start; the baseline call started: {e['baseline_started'] or 'NOTHING'}; {e['dongle_dependencies']} dongle dependencies x faults = {n} calls; "
              f"starts under a fault: {len(starts)}; calls that left a log error of ours: {sum(1 for r in e['results'] if r['log'])}", ""]
        if e.get("note"):
            L += ["**" + e["note"] + "**", ""]
        if starts or any(r["log"] for r in e["results"]):
            L += ["| dongle entity | fault | gate | started | words left | log |", "|---|---|---|---|---|---|"]
            for r in e["results"]:
                if r["started"] or r["log"]:
                    L.append(f"| {r['dongle'].split('.', 1)[1][18:]} | {r['condition']} | {r['gate']} | {'; '.join(r['started'])[:70]} | {'; '.join(v for v in r['words'].values() if v)[:90].replace('|', '/')} | {'; '.join(r['log'])[:90].replace('|', '/')} |")
            L.append("")
        words = {}
        for r in e["results"]:
            for v in r["words"].values():
                if v:
                    words[v[:70]] = words.get(v[:70], 0) + 1
        L += ["words left by the refusals (count):"] + [f"- {n}x `{w}`" for w, n in sorted(words.items(), key=lambda x: -x[1])[:8]] + [""]
    L += [f"findings: {len(rep['findings'])}"]
    return "\n".join(L)
