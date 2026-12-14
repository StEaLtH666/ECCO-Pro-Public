#!/bin/bash
# Environment of the isolated Home Assistant scripts of the render rig (sourced by the other scripts of this folder). ISOLATED, loopback only, SYNTHETIC.
# Everything is a variable with a default for lane D2 of the 14 Dec 2026 isolated test phase; a second lane sets its own ECCO_ISO_LANE and ECCO_ISO_PORT.
HERE=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)         # .../tools/ui_rig/iso, seen from inside WSL (/mnt/c/...)
WT=$(cd "$HERE/../../.." && pwd)                             # the worktree that holds this tool (its ecco_sim is the one that is installed)
ISO=${ECCO_ISO_HOME:-$HOME/iso-ha}                           # the coordinator's installation: venv, python, uv cache, ha_iso.py helper (READ ONLY for the lanes)
LANE=${ECCO_ISO_LANE:-$ISO/lanes/d}                          # this instance's own directory (config, pid, log)
CFG=$LANE/config
PORT=${ECCO_ISO_PORT:-18132}
PY=$ISO/venv/bin/python
OUT=${ECCO_ISO_OUT:-$LANE/out}                               # scratch of the scripts (manifests, query files)
# the offline copy of the nine third-party card bundles (never committed, never copied into a repository)
TP=${ECCO_ISO_THIRDPARTY:-/mnt/c/ECCO/offline/evidence/gentle-commissioning-p0-20261211/p04/build/ui2/thirdparty/cards}
export UV_CACHE_DIR=$ISO/uvcache UV_PYTHON_INSTALL_DIR=$ISO/python UV_NO_CONFIG=1
mkdir -p $LANE $OUT
