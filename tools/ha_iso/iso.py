"""iso.py: the Windows-side driver of the isolated Home Assistant harness (standard library only).

Run it with   C:/Users/<WINDOWS_USER>/AppData/Local/Programs/Python/Python312/python.exe -I -B -X utf8 tools/ha_iso/iso.py <command> [args]

It forwards the command into the ecco-l3 distribution (wsl.exe --exec, no shell quoting involved), translating Windows paths
(C:/x or C:\\x) in any argument into /mnt/c/x. Two conveniences happen on THIS side because they need the repository's git:
  --src rev:<repo>@<commit>   export that commit's tree (home-assistant/, custom_components/, registry/ only) into a scratch folder
                              with `git ls-tree` and `git cat-file` (read-only plumbing) and use it as the package source;
  --src <path>                a worktree or any directory that holds home-assistant/packages.
Every other argument is passed through unchanged. Commands: see tools/ha_iso/README.md (build, start, stop, restart, status, states,
registry, logs, call, template, ws, webhook-id, report-load, validate-merge, inventory, check-sim).

Isolation: this driver only ever starts wsl.exe against the distribution named ECCO_ISO_DISTRO (default ecco-l3) as ECCO_ISO_USER
(default ecco-l3). It never runs wsl --shutdown or --terminate, never touches the coordinator's instance, never uses the network.
"""
from __future__ import annotations

import os
import re
import subprocess
import sys
import time
from pathlib import Path

DISTRO = os.environ.get("ECCO_ISO_DISTRO", "ecco-l3")
USER = os.environ.get("ECCO_ISO_USER", "ecco-l3")
HERE = Path(__file__).resolve().parent
SCRATCH = Path(os.environ.get("ECCO_ISO_SCRATCH", "C:/ECCO/workstreams/_tmp/iso/h1"))
PYBIN = "/home/ecco-l3/iso-ha/venv/bin/python"
EXPORT_DIRS = ("home-assistant", "custom_components", "registry", "frontend", "firmware")
FRONTEND_KEEP = ("/src/", "/examples/")   # of frontend/ only the sources and examples (the card id lists), never dist, tests or plates
FIRMWARE_FILE = "firmware/ecco_clock_dongle_stage3_4_free_power.yaml"   # of firmware/ only the entity definition and the headers (the simulator's entity list and port basis), never a build tree


def _keep(nm: str) -> bool:
    if nm.startswith("frontend/"):
        return any(k in nm for k in FRONTEND_KEEP)
    if nm.startswith("firmware/"):
        return nm == FIRMWARE_FILE or (nm.startswith("firmware/include/") and nm.endswith(".h"))
    return True

WIN_PATH = re.compile(r"^([A-Za-z]):[\\/](.*)$")


def to_wsl(p: str) -> str:
    m = WIN_PATH.match(p)
    if not m:
        return p
    return "/mnt/" + m.group(1).lower() + "/" + m.group(2).replace("\\", "/")


def _git(repo: str, *args: str, binary: bool = False, stdin: bytes | None = None) -> bytes:
    allowed = {"rev-parse", "ls-tree", "cat-file", "log", "show", "status", "diff"}
    if args[0] not in allowed:
        raise SystemExit(f"git {args[0]} is not allowed here")
    r = subprocess.run(["git", "-C", repo, *args], capture_output=True, input=stdin, check=True)
    return r.stdout


def export_commit(spec: str) -> tuple[str, dict]:
    """spec = '<repo>@<commit>'. Writes <SCRATCH>/src_<sha12>/ and returns (path, info). Idempotent. A tree exported before the firmware files were added (no firmware/ folder) is re-exported."""
    repo, _, rev = spec.rpartition("@")
    if not repo:
        raise SystemExit("--src rev:<repo>@<commit>")
    sha = _git(repo, "rev-parse", rev).decode().strip()
    dest = SCRATCH / f"src_{sha[:12]}"
    info = {"commit": sha, "repo": repo}
    if (dest / ".exported").exists() and (dest / "firmware").is_dir():
        return str(dest), info
    listing = _git(repo, "ls-tree", "-r", "-z", "--full-tree", sha, "--", *EXPORT_DIRS).split(b"\0")
    blobs = []
    for ent in listing:
        if not ent:
            continue
        meta, _, name = ent.partition(b"\t")
        mode, typ, obj = meta.decode().split()
        nm = name.decode()
        if typ == "blob" and _keep(nm):
            blobs.append((obj, nm))
    inp = "".join(o + "\n" for o, _n in blobs).encode()
    out = _git(repo, "cat-file", "--batch", stdin=inp)
    pos = 0
    for obj, name in blobs:
        nl = out.index(b"\n", pos)
        size = int(out[pos:nl].split()[2])
        data = out[nl + 1: nl + 1 + size]
        pos = nl + 1 + size + 1
        f = dest / name
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_bytes(data)
    (dest / ".exported").write_text(sha)
    return str(dest), info


def _arg(args: list[str], name: str, default: str = "") -> str:
    return args[args.index(name) + 1] if name in args else default


def source_report(args: list[str]) -> int:
    """source-report --label L --src <path | rev:<repo>@<commit>> --out DIR [--name N] [--port P] [--no-restart] [--no-sim]

    The whole load test of ONE package source, in order: build (with the simulator), start, live selftest of the simulator, load report with
    a restart probe, entity inventory, stop (always, also on failure), then the package-merge validator over the stopped instance's config.
    Everything lands in DIR as LOAD_<L>.md/json, INVENTORY_<L>.md/json, DASHBOARDS_<L>.json, MERGE_<L>.json and SELFTEST_<L>.txt.
    Options: --seed LABEL --clock ISO (start permissive from a saved restore state at a night clock), --deep (also the behaviour self-test), --no-netns (Python-level guard only; the default is the offline namespace), --custom-kit DIR (e.g. the intelligence kit).
    """
    label, src, out = _arg(args, "--label"), _arg(args, "--src"), _arg(args, "--out")
    name, port = _arg(args, "--name", "s_" + label.lower()), _arg(args, "--port", "18131")
    if not (label and src and out):
        raise SystemExit("source-report needs --label --src --out")
    sim = ["--sim", "--stubs", "--sim-option", "time_pub_s=15"] if "--no-sim" not in args else []
    for flag in ("--no-netns",):
        if flag in args:
            sim.append(flag)
    for kit in [args[i + 1] for i, a in enumerate(args) if a == "--custom-kit"]:
        sim += ["--custom-kit", kit]
    deep = ["--deep"] if "--deep" in args else []
    seed = ["--seed", _arg(args, "--seed")] if "--seed" in args else []
    clock = ["--clock", _arg(args, "--clock")] if "--clock" in args else []
    base = [sys.executable, "-I", "-B", "-X", "utf8", str(HERE / "iso.py")]

    def go(*a: str, capture: bool = False) -> int:
        r = subprocess.run([*base, *a], capture_output=capture, text=True)
        if capture:
            return r
        return r.returncode

    rc = go("build", "--name", name, "--port", port, "--src", src, *sim, *seed, "--dashboards")
    if rc:
        return rc
    srcpath = src
    if src.startswith("rev:"):
        srcpath, _info = export_commit(src[4:])
    try:
        rc = go("start", "--name", name, *clock)
        if rc:
            return rc
        if sim:
            r = go("selftest-sim", "--name", name, *deep, capture=True)
            Path(out).mkdir(parents=True, exist_ok=True)
            (Path(out) / f"SELFTEST_{label}.txt").write_text(r.stdout + r.stderr, encoding="utf-8")
            print("selftest rc", r.returncode)
        time.sleep(35)   # a minute of real operation first: the heartbeat automation and the template sensors settle
        go("report-load", "--name", name, "--out", out, "--label", label, *clock, *([] if "--no-restart" in args else ["--restart"]))
        go("inventory", "--name", name, "--src", srcpath, "--out", out, "--label", label)
        rd = go("dashboards", "--name", name, capture=True)
        (Path(out) / f"DASHBOARDS_{label}.json").write_text(rd.stdout, encoding="utf-8")
    finally:
        go("stop", "--name", name)
    go("validate-merge", "--name", name, "--out", out, "--label", label, "--dashboards-from", str(Path(srcpath) / "home-assistant" / "dashboards"))
    return 0


def main(argv: list[str]) -> int:
    args = list(argv)
    if args and args[0] == "source-report":
        return source_report(args[1:])
    info = None
    for i, a in enumerate(args):
        if a == "--src" and i + 1 < len(args) and args[i + 1].startswith("rev:"):
            path, info = export_commit(args[i + 1][4:])
            args[i + 1] = path
    if info and args and args[0] == "build" and "--src-info" not in args:
        import json

        args += ["--src-info", json.dumps(info)]
    module = "ecco_iso.cli"
    if args and args[0] == "scenario":          # lane H2: run one behaviour suite (tools/ha_iso/scenarios) against a running instance
        module, args = "scenarios.cli", args[1:]
    wargs = [to_wsl(a) for a in args]
    lane = os.environ.get("ECCO_ISO_LANE", "h1")
    env = ["/usr/bin/env", "PYTHONPATH=" + to_wsl(str(HERE)), "PYTHONDONTWRITEBYTECODE=1",
           f"PYTHONPYCACHEPREFIX=/home/ecco-l3/iso-ha/lanes/{lane}/pycache", "PYTHONUNBUFFERED=1"]
    for k in ("ECCO_ISO_LANE", "ECCO_ISO_PORTS", "ECCO_ISO_NETNS"):       # lane H2: the lane, its ports and the route reach the distribution
        if os.environ.get(k):
            env.append(f"{k}={os.environ[k]}")
    cmd = ["wsl.exe", "-d", DISTRO, "-u", USER, "--exec", *env, PYBIN, "-B", "-m", module, *wargs]
    r = subprocess.run(cmd)
    return r.returncode


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
