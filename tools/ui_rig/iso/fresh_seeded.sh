#!/bin/bash
# Build a FRESH instance: config, first boot (HA creates its own database and onboarding), stop, seed the recorder through its own classes, start again on the
# base clock. usage: fresh_seeded.sh [clock-iso] [now-ms]     (defaults: the base scenario moment 12 Dec 2026 15:00 UTC)
. "$(dirname "${BASH_SOURCE[0]}")/env.sh"
CLOCK=${1:-2026-12-12T15:00:00+00:00}
NOWMS=${2:-1797087600000}
bash $HERE/stop.sh
bash $HERE/build_config.sh fresh
bash $HERE/start.sh $CLOCK > $OUT/first_boot.txt 2>&1; head -3 $OUT/first_boot.txt
$PY $ISO/tools/ha_iso.py onboard $CFG $PORT        # the coordinator's helper also promotes the http config
$PY $HERE/ws.py $PORT $CFG $HERE/promote.json | cut -c1-200     # (a second promote answers "no pending config": harmless)
sleep 8
bash $HERE/stop.sh
sleep 2
echo "--- seeding (HA stopped)"
$PY $WT/tools/ui_rig/ecco_sim/seed/seed_history.py --scenarios $CFG/custom_components/ecco_sim/data/scenarios.json --now-ms $NOWMS --write --wipe --config-dir $CFG --out-manifest $OUT/seed_manifest.json
echo "--- start again"
bash $HERE/start.sh $CLOCK > $OUT/second_boot.txt 2>&1; head -4 $OUT/second_boot.txt
