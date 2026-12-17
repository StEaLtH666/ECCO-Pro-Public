"""run_suites.py: the test runner of the lane-H2 behaviour suites (Windows side, standard library only). ONE command per run; an exit code; a short report.

  PY tools/ha_iso/scenarios/run_suites.py --src rev:<repo>@<commit> --label L --out DIR [--suites alerts,scripts,restart,recorder,egress] [--only sec,sec]
                                          [--seed permissive_cfe3643] [--lane h2] [--ports 18135,18136] [--egress-minutes 10] [--keep] [--list]

For each suite it builds ONE instance from the source (the simulator, the stubs, the seed), starts it in the offline network namespace at the suite's clock, runs the
suite inside the distribution, stops the instance (always, by its pid file), and records the exit code. The egress suite runs BESIDE the first other suite so that the
instance it watches is loaded. Before anything it runs the offline checks of this folder and `check-sim` (does the simulator still match the firmware of the source).
Exit code 0: every check of every suite held. 1: a check failed. 2: a suite could not run. 3: the simulator's port basis is stale (read SIMCHECK first).
PY is C:/Users/<WINDOWS_USER>/AppData/Local/Programs/Python/Python312/python.exe -I -B -X utf8. Set TEMP and TMP to your scratch folder first. Everything observed is SIMULATED.
"""
from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
ISO = HERE.parent / "iso.py"
SUITES = {"alerts": "2026-12-15T02:30:00+00:00", "clocks": "2026-12-15T02:30:00+00:00", "scripts": "2026-12-15T02:30:00+00:00", "restart": "2026-12-15T02:30:00+00:00", "recorder": "2026-12-15T02:30:00+00:00", "egress": "2026-12-15T02:30:00+00:00"}


def iso(*args: str, capture: bool = False, env: dict | None = None):
    cmd = [sys.executable, "-I", "-B", "-X", "utf8", str(ISO), *args]
    r = subprocess.run(cmd, capture_output=capture, text=True, env=env)
    return r


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--src", required=False)
    ap.add_argument("--label", default="run")
    ap.add_argument("--out", default="")
    ap.add_argument("--suites", default="alerts,clocks,scripts,restart,recorder,egress")
    ap.add_argument("--only", default="")
    ap.add_argument("--seed", default="permissive_cfe3643")
    ap.add_argument("--lane", default=os.environ.get("ECCO_ISO_LANE", "h2"))
    ap.add_argument("--ports", default=os.environ.get("ECCO_ISO_PORTS", "18135,18136"))
    ap.add_argument("--egress-minutes", default="10")
    ap.add_argument("--keep", action="store_true")
    ap.add_argument("--list", action="store_true")
    a = ap.parse_args(argv)
    if a.list:
        print("\n".join(f"{k}  (clock {v})" for k, v in SUITES.items()))
        return 0
    if not a.src or not a.out:
        print("--src and --out are required")
        return 2
    os.environ["ECCO_ISO_LANE"], os.environ["ECCO_ISO_PORTS"] = a.lane, a.ports
    port = int(a.ports.split(",")[0])
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    results = []
    chk = iso("check-sim", "--src", a.src, "--label", a.label, "--out", str(out), capture=True)
    stale = chk.returncode == 3
    (out / f"RUN_{a.label}_checksim.txt").write_text(chk.stdout + chk.stderr, encoding="utf-8")
    pure = subprocess.run([sys.executable, "-I", "-B", "-X", "utf8", str(HERE.parent / "tests" / "test_h2_pure.py")], capture_output=True, text=True)
    results.append(("offline checks (test_h2_pure.py)", pure.returncode, pure.stdout.strip().splitlines()[-1] if pure.stdout.strip() else pure.stderr[-200:]))
    suites = [s for s in a.suites.split(",") if s]
    egress_beside = next((s for s in suites if s != "egress"), None)    # the first suite or the first section of it
    jobs = []      # (suite, label of the section or None, clock, --only text or "", extra build flags)
    sys.path.insert(0, str(HERE.parent))
    for s in suites:
        if s == "clocks":
            from scenarios import suite_clocks

            chosen = a.only.split(",") if a.only else list(suite_clocks.SECTION_CLOCKS)
            jobs += [(s, sec, suite_clocks.SECTION_CLOCKS.get(sec, SUITES[s]), sec, (["--no-seed"] if sec in suite_clocks.SECTION_SEEDS else []) + list(getattr(suite_clocks, "SECTION_FLAGS", {}).get(sec, []))) for sec in chosen]
        elif s == "restart":
            from scenarios import suite_restart

            wanted = a.only.split(",") if a.only else list(suite_restart.SECTIONS) + list(suite_restart.SECTION_BUILD)
            base = [w for w in wanted if w not in suite_restart.SECTION_BUILD]
            if base:
                jobs.append((s, None, SUITES[s], ",".join(base), []))
            for sec, flags in suite_restart.SECTION_BUILD.items():
                if sec in wanted:
                    jobs.append((s, sec, SUITES[s], sec, flags))
        elif s == "egress" and egress_beside:
            continue            # it runs BESIDE the first other suite (a loaded instance), not alone
        else:
            jobs.append((s, None, SUITES.get(s), a.only if (a.only and len(suites) == 1) else "", []))
    for s, sec, clock, only_txt, build_flags in jobs:
        if s not in SUITES:
            results.append((s, 2, "unknown suite"))
            continue
        name = f"s_{s}{'_' + sec if sec else ''}_{a.label}"[:30]
        seed_flags = [] if "--no-seed" in build_flags else ["--seed", a.seed]
        rc_b = iso("build", "--name", name, "--port", str(port), "--src", a.src, "--sim", "--stubs", "--sim-option", "time_pub_s=15", *seed_flags, "--dashboards", *[f for f in build_flags if f != "--no-seed"], capture=True)
        if rc_b.returncode:
            results.append((s, 2, "build failed: " + (rc_b.stdout + rc_b.stderr)[-200:]))
            continue
        st = iso("start", "--name", name, "--clock", clock, capture=True)
        if '"running": true' not in st.stdout:
            iso("stop", "--name", name, capture=True)
            results.append((s, 2, "start failed: " + (st.stdout + st.stderr)[-200:]))
            continue
        extra = ["--only", only_txt] if only_txt else []
        procs = []
        try:
            if s == egress_beside and "egress" in suites and not any(n.startswith("egress (") for n, _r, _l in results):
                env = dict(os.environ, ECCO_EGRESS_MINUTES=a.egress_minutes)
                procs.append(("egress", subprocess.Popen([sys.executable, "-I", "-B", "-X", "utf8", str(ISO), "scenario", "run", "egress", "--name", name, "--out", str(out).replace("\\", "/"), "--label", a.label],
                                                          stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, env=env)))
            r = iso("scenario", "run", s, "--name", name, "--out", str(out).replace("\\", "/"), "--label", a.label + ("_" + sec if sec else ""), *extra, capture=True)
            (out / f"RUN_{a.label}_{s}{'_' + sec if sec else ''}.log").write_text(r.stdout + r.stderr, encoding="utf-8")
            last = (r.stdout.strip().splitlines() or [""])[-1]
            results.append((s + (":" + sec if sec else ""), r.returncode, last))
            for nm, p in procs:
                txt = p.communicate(timeout=2400)[0]
                (out / f"RUN_{a.label}_{nm}.log").write_text(txt, encoding="utf-8")
                results.append((nm + " (beside " + s + ")", p.returncode, (txt.strip().splitlines() or [""])[-1]))
        finally:
            if s != "egress" or not procs:
                pass
            if not a.keep:
                iso("stop", "--name", name, capture=True)
    lines = [f"# RUN {a.label}: {a.src}", "", "SIMULATED (a real Home Assistant engine, a simulated dongle).", "", "| suite | exit | last line |", "|---|---|---|"]
    worst = 0
    for nm, rc, last in results:
        lines.append(f"| {nm} | {rc} | {last[:140]} |")
        worst = max(worst, rc if rc in (1, 2) else (1 if rc else 0))
    if stale:
        lines += ["", "THE SIMULATOR'S PORT BASIS IS STALE for this source (check-sim exit 3): read RUN_%s_checksim.txt before trusting a simulated behaviour." % a.label]
    (out / f"RUN_{a.label}.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))
    return 3 if stale and worst == 0 else worst


if __name__ == "__main__":
    sys.exit(main())
