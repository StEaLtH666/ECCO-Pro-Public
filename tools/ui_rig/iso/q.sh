#!/bin/bash
# usage: q.sh <query json file>   : run websocket commands against the instance
. "$(dirname "${BASH_SOURCE[0]}")/env.sh"
exec $PY $HERE/ws.py $PORT $CFG "$1"
