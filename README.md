# NVLabs AI Island

A native PyQt6 desktop quota display for XFCE on X11. Phase 1 uses **Demo** data throughout, including the Herdr session. Both percentages in the pill show simulated five-hour usage.

![Collapsed island](screenshots/collapsed.png)

![Expanded dashboard](screenshots/expanded.png)

## Launch

From the project directory, run as your desktop user.

```sh
./launch.sh
./launch.sh --scenario warning
```

Run one command at a time. Available scenarios are normal, [warning](screenshots/warning.png), [exhausted](screenshots/exhausted.png), [offline](screenshots/offline.png), [stale](screenshots/stale.png) and [unknown](screenshots/unknown.png). Each scenario applies to both providers. The normal scenario starts Claude Code at 72% with 46% weekly usage and Codex at 38% with 21% weekly usage.

- Click the pill to expand. Click the dashboard background or press Escape while focused to collapse. Switching focus to another window also collapses it.
- Click the gear for a read-only settings summary and again to return. Refresh updates the local check time and replays the bars. Mock percentages remain fixed. Session and weekly deadlines advance when due on refresh.
- **Right-click anywhere on the island to quit.** No startup service or panel plugin is installed.

## Dependencies

The assessed host already has the required packages. Use the desktop's Python 3.14 with Kali packages python3-pyqt6, python3-pyqt6.qtsvg and python3-xlib. Tested versions are 6.12.0-2, 6.12.0-2 and 1.0-1 respectively. Qt needs the xcb platform plugin and its libraries including libxcb-cursor. Text uses DejaVu Sans and system glyph fallback. The two original SVG assets are bundled.

For a separate Python environment with Qt-compatible system libraries, use the dependency list in requirements.txt. Only the system packages were tested here. No CLI tools or account files are needed for Demo operation.

## Configuration

The first launch creates `~/.config/nvlabs-ai-island/config.json`. Edit the JSON and relaunch. Absolute XDG_CONFIG_HOME, XDG_CACHE_HOME and XDG_STATE_HOME overrides are honored. The cache directory under ~/.cache is reserved and empty. Rotating logs in ~/.local/state/nvlabs-ai-island/island.log record startup, shutdown and configuration errors. Invalid files remain untouched and the app uses all defaults.

| Key | Default | Accepted values |
|---|---|---|
| position | below | below uses the usable work area. overlay uses the full screen and can obscure panel buttons |
| x_offset, y_offset | 0, 3 | Integers from -10000 to 10000, clamped to the selected area |
| width, height | 200, 28 | 196–320 and 26–48 logical pixels |
| expanded_width, expanded_height | 360, 420 | 330–720 and 390–840 logical pixels |
| theme | midnight | midnight or slate |
| animation_ms | 220 | 0–2000. Zero disables animation. Bars use twice the window duration |
| hover | false | Boolean. When true, entering opens without requesting focus and leaving closes |
| refresh_seconds | 60 | Integer 1–86400 |

Position follows the primary screen. On this host the default top edge is 38 logical pixels. See [environment assessment](ASSESSMENT.md) and [verification report](PHASE1.md).

## Verification

From the repository root, run the tests and optionally regenerate the app-only screenshots.

```sh
env -u DISPLAY -u QT_QPA_PLATFORMTHEME QT_QPA_PLATFORM=offscreen python3 -m unittest -v
env -u DISPLAY -u QT_QPA_PLATFORMTHEME QT_QPA_PLATFORM=offscreen python3 -m tests.capture
```

The offscreen plugin may report that it cannot raise windows. Native checks additionally require Xvfb, xvfb-run, xauth, dbus-run-session, xfwm4, xdotool, xprop and xwininfo. Use an isolated display for the scripted mouse and keyboard actions. The following commands create temporary XDG directories and a private D-Bus session.

```sh
ISOLATED_X11=$(mktemp -d) xvfb-run -a -s '-screen 0 1920x1080x24' dbus-run-session -- sh tests/check_x11.sh
COMPOSITOR=off ISOLATED_X11=$(mktemp -d) xvfb-run -a -s '-screen 0 1920x1080x24' dbus-run-session -- sh tests/check_x11.sh
sh tests/stress.sh
```

The stress run measures process CPU and Linux resident memory during idle and 150 expand/collapse cycles. Screenshots come from QWidget.grab on the offscreen backend. No desktop pixels are captured.

## Code map

- `island/__main__.py` wires together the application, settings and mock providers.
- `providers.py` defines the provider protocol, immutable quota snapshots and reset arithmetic.
- `config.py` manages XDG locations, validation and local logs.
- `window.py`, `dashboard.py` and `motion.py` handle geometry, custom painting, interactions and animation.
- `x11.py` listens for window manager property and lifecycle events through a Qt socket notifier. It uses no input grabs, global input listeners, polling subprocesses or screen reservations.
