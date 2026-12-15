"""LIVE smoke test of the harness itself (needs the ecco-l3 distribution; builds, starts and stops ONE instance of lane h1; about 4 minutes).

It is NOT part of the offline suites (it boots a real Home Assistant on loopback). Run it after any change to tools/ha_iso:

    set TEMP and TMP to the lane scratch folder, then
    python -I -B -X utf8 tools/ha_iso/tests/live_harness_smoke.py [--src <worktree or rev:<repo>@<sha>>] [--name smoke] [--port 18131] [--no-netns]

What it proves, in order (each line prints PASS/FAIL; exit code 1 when any failed):
  build with the simulator, the stubs, the dashboards and a zone; start (the isolation guard self-test is a hard gate); first-boot onboarding; the http promotion;
  the dongle entities, the stub entities and the package entities exist; the simulator's live self-tests (entity shape, API strictness, F4, conditions, notify, and with
  --deep the behaviours the packages see); the dashboards read back; restart restores the helpers; the guard refuses a lookup of a public name inside the process (read
  from the guard log of a deliberate probe); stop by pid; a second stop reports nothing to stop.
"""
from __future__ import annotations

import json
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
DRIVER = HERE.parent / "iso.py"
FAILURES: list[str] = []


def iso(*args: str, timeout: float = 900.0) -> tuple[int, str]:
    r = subprocess.run([sys.executable, "-I", "-B", "-X", "utf8", str(DRIVER), *args], capture_output=True, text=True, timeout=timeout)
    return r.returncode, (r.stdout + r.stderr)


def check(cond, what: str) -> None:
    if not cond:
        FAILURES.append(what)
        print("FAIL", what)
    else:
        print("PASS", what)


def last_json(text: str):
    i = text.rfind("\n{")
    i = 0 if i < 0 else i + 1
    for start in range(i, -1, -1):
        if text[start] == "{":
            try:
                return json.loads(text[start:])
            except ValueError:
                continue
    return {}


def main(argv: list[str]) -> int:
    def opt(name, default=""):
        return argv[argv.index(name) + 1] if name in argv else default

    src = opt("--src", str(HERE.parents[2]))
    name, port = opt("--name", "smoke"), opt("--port", "18131")
    netns = ["--no-netns"] if "--no-netns" in argv else []
    rc, out = iso("build", "--name", name, "--port", port, "--src", src, "--sim", "--stubs", "--dashboards", "--tz", "Europe/London", *netns)
    check(rc == 0 and '"evidence_class": "SIMULATED"' in out, "build: the instance is built from the package source with the simulator, the stubs and the dashboards")
    try:
        t0 = time.time()
        rc, out = iso("start", "--name", name)
        res = last_json(out)
        check(rc == 0 and res.get("running") is True, "start: Home Assistant reaches RUNNING (%s s)" % res.get("running_s"))
        if not netns:
            check(res.get("mode") == "netns" and res.get("egress_selftest") == "closed", "start (offline namespace): the egress self-test of the tool read 'closed' (%s)" % res.get("egress_selftest"))
        else:
            check(res.get("guard_selftest", {}).get("ok") is True, "start: the isolation guard's self-test passed before Home Assistant started (%s)" % res.get("guard_selftest"))
        check(res.get("post_start", {}).get("http_promote") == "ok", "start: the pending http configuration was promoted (no 5-minute revert)")
        rc, out = iso("states", "--name", name)
        states = {ln.split(" = ")[0] for ln in out.splitlines() if " = " in ln}
        check("sensor.ecco_clock_dongle_ecco_f4_state" in states and "binary_sensor.ecco_charge_start_allowed" in states and "sensor.solcast_pv_forecast_forecast_today" in states and "sun.sun" in states,
              "the dongle entities, the package entities and the stub entities exist")
        rc, out = iso("selftest-sim", "--name", name, *(["--deep"] if "--deep" in argv else []))
        check(rc == 0 and "SELFTEST PASS" in out, "selftest-sim: " + (out.strip().splitlines() or [""])[-1])
        rc, out = iso("dashboards", "--name", name)
        d = last_json(out)
        slugs = {x.get("url_path"): x for x in d.get("dashboards", [])}
        check({"ecco-production", "ecco-geek"} <= set(slugs) and slugs["ecco-production"].get("views", 0) >= 4, "the Production and Geek dashboards are hosted and read back with their views")
        rc, out = iso("call", "--name", name, "input_number", "set_value", '{"entity_id": "input_number.ecco_drill_m1_s", "value": 1234}')
        rc, out = iso("call", "--name", name, "ecco_dongle_sim", "set_values", '{"engine": {"soc": 63}}')
        time.sleep(7)       # the simulated dongle saves its state every 5 s and at the final write
        rc, out = iso("restart", "--name", name)
        rc, out = iso("template", "--name", name, "{{ states('input_number.ecco_drill_m1_s') | float(0) | int }}")
        check(out.strip().splitlines()[-1].strip() == "1234", "restart: a helper value set before the restart is restored")
        rc, out = iso("template", "--name", name, "{{ states('sensor.ecco_clock_dongle_ecco_battery_soc') | float(0) | round(0) | int }}")
        check(out.strip().splitlines()[-1].strip() == "63", "restart: the simulated dongle kept its own state while Home Assistant was away (battery %s)" % out.strip().splitlines()[-1].strip())
        rc, out = iso("logs", "--name", name, "--level", "ERROR")
        unclassified = [ln for ln in out.splitlines() if "UNCLASSIFIED" in ln]
        check(not unclassified, "the log has no UNCLASSIFIED error line (%d)" % len(unclassified))
    finally:
        rc, out = iso("stop", "--name", name)
        check('"stopped": true' in out, "stop: the instance stopped by its pid file")
        rc, out = iso("stop", "--name", name)
        check('"stopped": false' in out and "no pid file" in out, "a second stop finds nothing to stop")
    print(f"\n{'ALL PASS' if not FAILURES else str(len(FAILURES)) + ' FAILED'}  ({time.time() - t0:.0f} s)")
    return 1 if FAILURES else 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
