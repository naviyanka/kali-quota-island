#!/bin/sh
# Run under xvfb-run and dbus-run-session only
set -eu
: "${ISOLATED_X11:?use the documented isolated command}"
export XDG_CONFIG_HOME="$ISOLATED_X11/config" XDG_CACHE_HOME="$ISOLATED_X11/cache" XDG_STATE_HOME="$ISOLATED_X11/state"
unset SESSION_MANAGER QT_QPA_PLATFORMTHEME
export GIO_USE_VFS=local NO_AT_BRIDGE=1 QT_NO_XDG_DESKTOP_PORTAL=1
xfwm4 --compositor="${COMPOSITOR:-on}" &
wm=$!
trap 'kill "$wm" 2>/dev/null || true' EXIT
sleep 1
./launch.sh --demo &
pid=$!
sleep 1
wid=$(xdotool search --onlyvisible --pid "$pid" --name 'Kali Quota Island' | head -1)
test -n "$wid"
xprop -id "$wid" _NET_WM_WINDOW_TYPE _NET_WM_STATE
xwininfo -id "$wid" -shape | grep -E 'shape|Shape'
check_size() {
    eval "$(xdotool getwindowgeometry --shell "$wid")"
    echo "$X $Y $WIDTH $HEIGHT"
    test "$WIDTH $HEIGHT" = "$1 $2"
    test "$X" = "$(( (1920-WIDTH)/2 ))"
    test "$Y" = 3
}
check_size 200 28
xdotool mousemove 960 16 click 1
sleep .5
check_size 360 420
xdotool key Escape
sleep .5
check_size 200 28
xdotool mousemove 960 16 click 3
wait "$pid"
cat "$XDG_STATE_HOME/nvlabs-ai-island/island.log"
python3 -m tests.desktop
if [ "${MEASURE:-0}" = 1 ]; then python3 -m tests.measure; fi
