"""Locations inside the ecco-l3 distribution and helpers for the instance layout.

An INSTANCE lives in <lane_dir>/<name>/ :
    config/      the Home Assistant configuration directory (configuration.yaml, packages/, secrets.yaml, .storage, db, logs)
    run/         pid, stdout log, the build manifest copy
The shared venv, the standalone Python and the coordinator's own instance are READ-ONLY here: nothing in this module writes to
them, and `assert_writable` refuses any write target outside the lane directory.
"""
from __future__ import annotations

import os
from pathlib import Path

ISO_HOME = Path(os.environ.get("ECCO_ISO_HOME", "/home/ecco-l3/iso-ha"))
VENV_PY = ISO_HOME / "venv" / "bin" / "python"
COORDINATOR_CONFIG = ISO_HOME / "config"          # NEVER touched
DEFAULT_LANE = os.environ.get("ECCO_ISO_LANE", "h1")   # lane H2 (14 Dec 2026): the lane name comes from the environment, so one harness serves every lane
# only these are valid instance ports for this lane (the brief's allocation); other lanes pass their own via ECCO_ISO_PORTS
LANE_PORTS = {"h1": (18131, 18141), "h2": (18135, 18136)}

HERE = Path(__file__).resolve().parent            # .../tools/ha_iso/ecco_iso
TOOLS = HERE.parent                               # .../tools/ha_iso
SIM_SRC = TOOLS / "ecco_dongle_sim"
STUBS_SRC = TOOLS / "ecco_ext_stubs"
RUN_HASS = HERE / "run_hass.py"


def lane_dir(lane: str = DEFAULT_LANE) -> Path:
    return ISO_HOME / "lanes" / lane


def instance_dir(lane: str, name: str) -> Path:
    return lane_dir(lane) / name


def config_dir(lane: str, name: str) -> Path:
    return instance_dir(lane, name) / "config"


def run_dir(lane: str, name: str) -> Path:
    return instance_dir(lane, name) / "run"


def assert_writable(path: Path, lane: str) -> None:
    """Refuse a write target outside <lane_dir>. Defence against a mistyped --dir that would reach the coordinator's instance."""
    p = Path(os.path.abspath(path))
    root = Path(os.path.abspath(lane_dir(lane)))
    if root != p and root not in p.parents:
        raise SystemExit(f"refusing to write outside the lane directory: {p} (lane dir {root})")
    if COORDINATOR_CONFIG == p or COORDINATOR_CONFIG in p.parents:
        raise SystemExit("refusing to touch the coordinator's instance")


def allowed_ports(lane: str) -> tuple[int, ...]:
    env = os.environ.get("ECCO_ISO_PORTS")
    if env:
        return tuple(int(x) for x in env.split(","))
    return LANE_PORTS.get(lane, ())
