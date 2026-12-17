#!/bin/bash
# Home Assistant's own check_config over the instance's config (read only)
. "$(dirname "${BASH_SOURCE[0]}")/env.sh"
export PATH=$ISO/venv/bin:$PATH
cd $ISO
python -m homeassistant --script check_config -c "$CFG" 2>&1 | tail -${1:-60} | cut -c1-260
