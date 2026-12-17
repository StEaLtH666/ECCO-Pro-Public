#!/bin/bash
# prints the path of the instance's test token file (NOT the token): the render tool reads the file itself through wsl.exe and never prints it
. "$(dirname "${BASH_SOURCE[0]}")/env.sh"
echo $CFG/.iso_token
