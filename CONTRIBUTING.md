# Contributing

Open an issue before starting a large change. Small fixes can go straight to a pull request.

## Set up

Install the packages listed in the [README](README.md#requirements), then run the app with simulated data. Demo mode calls no provider CLI.

```sh
./launch.sh --demo
```

Quit an installed copy first. Only one instance runs per user.

## Test

```sh
env -u DISPLAY -u QT_QPA_PLATFORMTHEME QT_QPA_PLATFORM=offscreen python3 -m unittest
```

For window placement, focus or pointer changes, also run the native check on a virtual display. It needs Xvfb, xvfb-run, xauth, dbus-run-session, xfwm4, xdotool, xprop and xwininfo.

```sh
ISOLATED_X11=$(mktemp -d) xvfb-run -a -s '-screen 0 1920x1080x24' dbus-run-session -- sh tests/check_x11.sh
```

## Pull requests

- Keep each change focused, and add a test for new behaviour or a fixed bug.
- Keep slow work off the GUI thread.
- Never log or display raw provider output, account details or conversation text.
- Use simulated data in fixtures and screenshots.
- State which distribution, desktop and display server you tested.
- Update the README and changelog when users will notice the change.

Contributions are accepted under the project license, GPL-3.0-or-later.
