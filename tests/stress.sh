#!/bin/sh
set -eu
export ISOLATED_X11="$(mktemp -d)" MEASURE=1 CYCLES=150
exec xvfb-run -a -s '-screen 0 1920x1080x24' dbus-run-session -- sh tests/check_x11.sh
