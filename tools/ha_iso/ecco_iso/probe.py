"""Gate probe: what a named set of OUTPUTS (gates, readiness words, headroom, plan inputs) read at fixed delays after one dongle entity is made unavailable or unknown, from a permissive baseline.

Why: the fail-open matrix (failopen.py) judges every output after a 2 s settle. When it reports a permit that stays open (for example `sensor.ecco_readiness_gentle` while the grid CT clamp is
unavailable) the first question is "is that only the settle time, or does the permit really stay open?". This probe reads the outputs at 3, 10, 30 and 65 s (the 60 s of the trust sensors and
the minute re-render of time-pattern templates are inside the last reading), so a late closing is seen and a permit that never closes is shown for what it is.

    PY DRIVER probe --name N --out DIR --label L [--only KEY]... [--condition unavailable|unknown]... [--output ENTITY_ID]...

Evidence class: SIMULATED (a real Home Assistant engine, synthetic helpers, a simulated dongle).
"""
from __future__ import annotations

import json
import time
from pathlib import Path

from . import paths, profiles
from .client import Ha
from .failopen import wait_permissive

DEFAULT_OUTPUTS = [
    "sensor.ecco_readiness_gentle", "sensor.ecco_readiness_gentle_blockers", "sensor.ecco_readiness_start_headroom", "sensor.ecco_gentle_plan_inputs", "sensor.ecco_gentle_auto_request",
    "sensor.ecco_schedule_gate_dump", "sensor.ecco_schedule_gate_free_power", "sensor.ecco_schedule_manual_restore",
    "binary_sensor.ecco_charge_start_allowed", "binary_sensor.ecco_export_start_allowed", "sensor.ecco_grid_power", "sensor.ecco_battery_soc",
]
DEFAULT_KEYS = ["ecco_grid_power_ct_clamp", "ecco_battery_soc", "ecco_pv_power", "ecco_load_power", "ecco_battery_output_power", "ecco_inverter_output_power", "last_telemetry_update",
                "gentle_charge_active", "free_power_active", "dump_to_grid_snapshot_valid"]
TIMES = (3, 10, 30, 65)


def _read(ha: Ha, outputs: list[str]) -> dict:
    out = {}
    for o in outputs:
        s = ha.state(o)
        out[o] = None if s is None else str(s["state"])[:70]
    return out


def run(lane: str, name: str, port: int, *, keys: list[str] | None = None, conditions=("unavailable", "unknown"), outputs: list[str] | None = None, times=TIMES,
        scenario: str = "normal_night", progress=print) -> dict:
    ha = Ha(paths.config_dir(lane, name), port)
    outputs = outputs or DEFAULT_OUTPUTS
    keys = keys or DEFAULT_KEYS
    ha.call("ecco_dongle_sim", "load_scenario", {"name": scenario})
    profiles.restage(ha)
    time.sleep(8)
    base_open = wait_permissive(ha, progress=progress)
    base = _read(ha, outputs)
    rows = []
    t_all = time.time()
    for key in keys:
        for cond in conditions:
            ha.call("ecco_dongle_sim", "set_condition", {"keys": [key], "condition": cond, "stale_age_s": 7200})
            t0 = time.time()
            reads = {}
            for t in times:
                time.sleep(max(0.0, t - (time.time() - t0)))
                reads[str(t)] = _read(ha, outputs)
            ha.call("ecco_dongle_sim", "set_condition", {"keys": [key], "condition": "ok"})
            # back to the baseline before the next entity (a package delay_on may take a minute)
            t1 = time.time()
            while time.time() - t1 < 150:
                time.sleep(3)
                now = _read(ha, outputs)
                if all(now[o] == base[o] or o in ("sensor.ecco_grid_power", "sensor.ecco_battery_soc", "sensor.ecco_readiness_start_headroom", "sensor.ecco_gentle_plan_inputs", "sensor.ecco_gentle_auto_request") for o in outputs):
                    break
            rows.append({"entity": key, "condition": cond, "reads": reads})
        progress(f"probe {key} done, {time.time() - t_all:.0f} s")
    ha.call("ecco_dongle_sim", "load_scenario", {"name": scenario})
    profiles.restage(ha)
    return {"baseline_fully_permissive": base_open, "baseline": base, "times_s": list(times), "rows": rows, "elapsed_s": round(time.time() - t_all)}


def render(rep: dict, label: str) -> str:
    L = [f"# Gate probe: {label} (SIMULATED)", "", f"baseline fully permissive: {rep['baseline_fully_permissive']}; readings at {rep['times_s']} s after the fault; {rep['elapsed_s']} s in total", "", "baseline:"]
    L += [f"- `{k}` = {v}" for k, v in rep["baseline"].items()]
    L += ["", "A row lists, for the last reading (the latest delay), every output that differs from its baseline, and (in brackets) the first delay at which it differed ('never' = it still reads its baseline at the last delay).", ""]
    L += ["| dongle entity | fault | outputs that changed (first delay) | outputs that never changed |", "|---|---|---|---|"]
    ts = [str(t) for t in rep["times_s"]]
    for r in rep["rows"]:
        changed, same = [], []
        for o, b in rep["baseline"].items():
            first = next((t for t in ts if r["reads"][t][o] != b), None)
            short = o.split(".", 1)[1].replace("ecco_", "")
            if first is None:
                same.append(short)
            else:
                changed.append(f"{short}: {b} -> {r['reads'][ts[-1]][o]} ({first} s)")
        L.append(f"| {r['entity']} | {r['condition']} | {'; '.join(changed) or '-'} | {', '.join(same) or '-'} |")
    return "\n".join(L) + "\n"
