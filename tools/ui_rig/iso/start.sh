#!/bin/bash
# Start the isolated instance in an OFFLINE network namespace and wait until the simulator has set its states. usage: start.sh [clock-iso]
# The coordinator's shared tool ha_offline_start.sh does the work: it runs an egress self-test (a connect to a public address must FAIL, else it refuses to start), runs Home
# Assistant with --no-pip inside `unshare -rn` (loopback only) and publishes 127.0.0.1:<port> through a unix-socket relay, then checks the egress again inside the running
# namespace. This script refuses to start Home Assistant any other way: there is no online fallback.
. "$(dirname "${BASH_SOURCE[0]}")/env.sh"
CLOCK=${1:-2026-12-12T15:00:00+00:00}
TOOL=$ISO/tools/ha_offline_start.sh
[ -x "$TOOL" ] || { echo "REFUSING: $TOOL is missing (the coordinator's offline start tool); an instance is never started outside the offline namespace"; exit 5; }
rm -f $CFG/home-assistant.log
bash $TOOL $CFG $PORT --clock $CLOCK || exit $?
# wait until ecco_sim has set its states (the scenario info sensor exists), then promote the http config
if [ -f $CFG/.iso_token ]; then
  for i in $(seq 1 60); do
    N=$($PY $ISO/tools/ha_iso.py template $CFG $PORT "{{ states('sensor.ecco_sim_scenario_info') }}" 2>/dev/null | cut -c1-80)
    case "$N" in *unknown*|*unavailable*|"") sleep 2;; *) echo "sim ready: $N"; break;; esac
  done
  # HA 2026.12 stages the http: YAML as an unconfirmed trial and reverts to the stable config (port 8123, all interfaces) and restarts after 5 minutes unless it is promoted
  $PY $HERE/ws.py $PORT $CFG $HERE/promote.json 2>&1 | cut -c1-200
fi
