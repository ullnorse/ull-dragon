#!/bin/bash
# Build the self-test with the ESP-IDF v5.5.1 install on this machine.
# Extra arguments go to idf.py, e.g. ./build.sh -p /dev/ttyACM0 flash monitor
set -euo pipefail
export IDF_TOOLS_PATH="${IDF_TOOLS_PATH:-/mnt/data/espressif/tools}"
. "${IDF_PATH:-/mnt/data/espressif/esp-idf}/export.sh" >/dev/null
cd "$(dirname "$0")"
if [ $# -eq 0 ]; then set -- build; fi
idf.py "$@"
