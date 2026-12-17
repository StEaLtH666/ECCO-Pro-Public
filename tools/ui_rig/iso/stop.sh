#!/bin/bash
# Stop the isolated instance: the coordinator's ha_offline_stop.sh stops ONLY the pids this config's start recorded (never by name).
. "$(dirname "${BASH_SOURCE[0]}")/env.sh"
exec bash $ISO/tools/ha_offline_stop.sh $CFG
