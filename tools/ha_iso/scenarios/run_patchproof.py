"""run_patchproof.py: prove a proposed package patch on a PATCHED COPY of the source (Windows side, standard library only).

  PY tools/ha_iso/scenarios/run_patchproof.py --src rev:<repo>@<commit> --file packages/ecco_pro.yaml=<patched file> --suite patchproof --label L --out DIR [--only sec,sec] [--clock ISO]

The source is exported with the harness, copied, the named files replaced by the patched versions, an instance built from the copy (seeded), started in the offline namespace, the
named suite run against it and the instance stopped. The repository and the pinned commit are not touched. Exit 0: every check held.
"""
from __future__ import annotations

import argparse
import os
import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
ISO = HERE.parent / "iso.py"


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--src", required=True)
    ap.add_argument("--file", action="append", default=[], help="<path under home-assistant/>=<patched file>")
    ap.add_argument("--suite", default="patchproof")
    ap.add_argument("--label", default="pp")
    ap.add_argument("--out", required=True)
    ap.add_argument("--seed", default="permissive_cfe3643")
    ap.add_argument("--clock", default="2026-12-15T02:30:00+00:00")
    ap.add_argument("--only", default="", help="the sections of the suite to run (default: all)")
    a = ap.parse_args(argv)
    import iso as driver

    lane, ports = os.environ.get("ECCO_ISO_LANE", "h2"), os.environ.get("ECCO_ISO_PORTS", "18135,18136")
    os.environ["ECCO_ISO_LANE"], os.environ["ECCO_ISO_PORTS"] = lane, ports
    root, _ = driver.export_commit(a.src[4:])
    scratch = Path(os.environ.get("ECCO_ISO_SCRATCH", "C:/ECCO/workstreams/_tmp/iso/h2"))
    dst = scratch / f"patched_{a.label}"
    if dst.exists():
        shutil.rmtree(dst)
    shutil.copytree(root, dst)
    for spec in a.file:
        rel, _, src = spec.partition("=")
        target = dst / "home-assistant" / rel
        if not target.is_file():
            print("no such file in the source:", rel)
            return 2
        shutil.copyfile(src, target)
    base = [sys.executable, "-I", "-B", "-X", "utf8", str(ISO)]
    name = f"pp_{a.label}"[:28]
    b = subprocess.run([*base, "build", "--name", name, "--port", ports.split(",")[0], "--src", str(dst).replace("\\", "/"), "--sim", "--stubs", "--sim-option", "time_pub_s=15", "--seed", a.seed, "--dashboards"], capture_output=True, text=True)
    if b.returncode:
        print("build failed", (b.stdout + b.stderr)[-300:])
        return 2
    rc = 2
    try:
        s = subprocess.run([*base, "start", "--name", name, "--clock", a.clock], capture_output=True, text=True)
        if '"running": true' not in s.stdout:
            print("start failed", (s.stdout + s.stderr)[-300:])
            return 2
        extra = ["--only", a.only] if a.only else []
        r = subprocess.run([*base, "scenario", "run", a.suite, "--name", name, "--out", str(a.out).replace("\\", "/"), "--label", a.label, *extra], capture_output=True, text=True)
        print(r.stdout[-1500:])
        rc = r.returncode
    finally:
        subprocess.run([*base, "stop", "--name", name], capture_output=True, text=True)
    return rc


if __name__ == "__main__":
    sys.exit(main())
