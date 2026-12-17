#!/bin/bash
# create the non-administrator test user (once) and write fresh tokens for it; prints no secret
. "$(dirname "${BASH_SOURCE[0]}")/env.sh"
exec $PY $HERE/make_user.py $CFG $PORT
