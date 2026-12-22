# NVLabs AI Island

A native PyQt6 desktop quota display for XFCE on X11. Live mode shows five-hour subscription usage. Claude needs an opt-in status-line sample. Live mode reads local Herdr activity. The images below show Phase 4 demo data.

![Collapsed island](screenshots/collapsed.png)

![Expanded dashboard](screenshots/expanded.png) ![Settings](screenshots/settings.png)

## Launch

From the project directory, run as your desktop user.

```sh
./launch.sh                     # Live
./launch.sh --demo              # Simulated, no CLI calls
./launch.sh --scenario warning  # Explicit demo scenario
```

A second launch exits while another instance holds the user state lock. Demo scenarios include normal, [warning](screenshots/warning.png), [exhausted](screenshots/exhausted.png), [offline](screenshots/offline.png), [stale](screenshots/stale.png) and [unknown](screenshots/unknown.png).

- Hover to expand, leave to collapse. Click to pin open and take focus, click again to unpin. With hover off, click expands or collapses. Escape unpins and collapses while focused. Right-click to quit.
- The gear opens the editor. Apply saves and updates the island. Defaults fills the editor, and Cancel discards changes. Hover for authentication state, each provider’s observation time and extra quota windows. The footer shows the newest successful sample across visible providers. The Live badge identifies the mode. Each card reports its own state.
- Refresh requests eligible providers. Live checks have a 30-second minimum interval. Failed checks back off exponentially up to one hour or the configured interval if longer. A longer provider retry delay wins when the CLI exposes it. Manual refresh cannot skip the wait. Demo refresh replays the simulation.

## Live data

**Codex** uses the installed ChatGPT-authenticated CLI. The app starts a short-lived stdio app-server, requests subscription limits and closes only that process. It does not start a thread or send prompts. No setup is required for an existing supported login.

**Claude Code** exposes rate limits through its status line after a normal response in a subscribed session. To supply data for a new interactive session, run this optional command in your working directory.

```sh
~/nvlabs-ai-island/claude-with-island
```

The launcher sets a quota-only status-line command for that session. It declines to launch if it detects an existing status line in user, project, local or standard managed settings. The bridge produces no terminal text of its own. It passes no prompts and leaves other sessions and settings files alone. Use Claude as usual. The island reads the sample on the next refresh. No sample means N/A. Refresh cannot force Claude to emit a new sample. The observation time is when the status line delivered the values, which can repeat between responses. The island does not query the interactive /usage page.

The bridge stores only numeric percentages, reset epochs and observation time in a mode-0600 file under the XDG cache directory. Samples are local to the desktop user and shared across sessions. Remove claude.json before switching accounts. Cached windows expire at reset or after one hour, whichever comes first. Old samples are ignored, and the next valid sample replaces the file. Full Codex snapshots stay in memory. The alert history stores threshold and reset metadata. See [Phase 2 results and limitations](PHASE2.md).

### Herdr activity

The live dashboard shows three agents per page. Scroll the dashboard or click the **Herdr header** to cycle through agent pages and sessions, including stopped sessions. Click an agent row to focus that pane inside Herdr. This explicit action can mark a completion seen. It does not activate a separate desktop window, start a session or send keys. The workspace-qualified pane ID appears next to the agent kind. Hover for focused workspace, counts and last activity availability.

Herdr supplies the status. Working and Idle reflect its reports. Input needed means an approval or a question. Completed means Herdr reported done. The right column shows quota availability. Only a fresh provider permission can confirm Available. Claude usage percentages alone cannot establish that permission. Missing information stays Unknown.

Session discovery runs independently from quota refresh. Live activity uses Herdr's local socket events plus periodic metadata reconciliation. No remote machine or terminal output is requested. Demo mode retains the simulated default session and never contacts Herdr. See [Phase 3 verification](PHASE3.md).

## Dependencies

The assessed host already has the required packages. Use the desktop's Python 3.14 with Kali packages python3-pyqt6, python3-pyqt6.qtsvg and python3-xlib. Tested versions are 6.12.0-2, 6.12.0-2 and 1.0-1 respectively. Qt needs the xcb platform plugin and its libraries including libxcb-cursor. Text uses DejaVu Sans and system glyph fallback. Local SVG assets are bundled. Notifications use notify-send from libnotify-bin and the desktop notification service.

For a separate Python environment with Qt-compatible system libraries, use the dependency list in requirements.txt. Only the system packages were tested here. Live checks use codex 0.179.0, claude 2.1.356 and herdr 0.9.5 on PATH. Demo needs none of these CLIs.

## Configuration

The first launch creates `~/.config/nvlabs-ai-island/config.json`. Use the gear for immediate changes or edit JSON while stopped. Absolute XDG_CONFIG_HOME, XDG_CACHE_HOME and XDG_STATE_HOME overrides are honored. The optional Claude bridge writes ~/.cache/nvlabs-ai-island/claude.json. Rotating logs in ~/.local/state/nvlabs-ai-island/island.log record startup, shutdown and configuration errors. Invalid files remain untouched and the app uses all defaults.

| Key | Default | Accepted values |
|---|---|---|
| position | below | below uses the usable work area. overlay uses the full screen and can obscure panel buttons |
| x_offset, y_offset | 0, 3 | Integers from -10000 to 10000, clamped to the selected area |
| width, height | 200, 28 | 196–320 and 26–48 logical pixels |
| expanded_width, expanded_height | 360, 420 | 330–720 and 390–840 logical pixels |
| show_claude, show_codex | true | Keep at least one visible. Hiding a card leaves quota monitoring and alerts active |
| show_herdr | true | Hiding Herdr also stops its monitoring |
| remaining | false | Display remaining quota and bars. Alerts always use consumed percentages |
| claude_color, codex_color | #DC9776, #74D9AD | Six hexadecimal digits with a leading # |
| notify_quota, notify_reset, notify_input | true | Separate live-only toggles |
| notify_done | false | Only observed Working → Completed transitions |
| thresholds | [80,90,100] | Three increasing integers from 1 to 100 |
| cooldown | 300 | 0–86400 seconds for repeat alerts of the same type |
| theme | midnight | midnight or slate |
| animation_ms | 220 | 0–2000. Zero disables animation. Bars use twice the window duration |
| hover | true | Boolean. When true, entering opens without requesting focus and leaving closes unless pinned or editing settings |
| herdr_seconds | 60 | Session discovery and fallback reconciliation, integer 5–3600 |
| refresh_seconds | 300 | Integer 1–86400. Live minimum 30. Existing config values are preserved |

Position follows the primary screen. On this host the default top edge is 38 logical pixels. See [environment assessment](ASSESSMENT.md) and [Phase 1 verification](PHASE1.md).

### Alerts and recovery

Fresh quota samples trigger the highest newly reached level per provider and window. A higher level can alert during cooldown. A previously full window needs a fresh lower reading after its known reset for a restoration alert. No alert is inferred from the clock alone. Agent alerts use Herdr state changes. Notification history in the XDG state directory survives restarts. Delivery is best effort and requires a working notification daemon. Demo mode never sends alerts.

Linux boot time and monotonic time detect sleep on the next local tick. Overdue checks run without cancelling a remaining retry delay. Below-panel positioning remains the default for new configurations. On X11, select **Layout → Position → Overlay** to bypass XFWM placement and anchor both sizes to the screen edge. The deployed overlay fits the measured central separator. If the tasklist grows into this space, choose **Below panel** to return to the managed work area.

## Optional deployment

The repository launcher works directly. For a user install run `./install.sh` from this checkout when desired. It refuses existing targets, places the app in ~/.local/lib/nvlabs-ai-island, creates ~/.local/bin/nvlabs-ai-island and writes a desktop launcher under XDG_DATA_HOME/applications. Keep the same checkout for `./uninstall.sh`, which removes only matching files and preserves configuration, cache, logs and modified files. The optional Claude wrapper remains in the checkout.

The disabled template in packaging/autostart.desktop is never installed. The optional `packaging/build-deb.sh /tmp/island.deb` builds a local Debian archive using dpkg-deb. It performs no installation. Desktop sessions need the provider CLIs on PATH.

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
- `live.py` handles CLI adapters and safe parsing. `claude_status.py` filters status-line input. `monitor.py` schedules independent workers and expiry.
- `herdr.py` handles local session discovery, metadata subscriptions and user-requested focus.
- `config.py` manages XDG locations, validation and local logs.
- `window.py`, `dashboard.py` and `motion.py` handle geometry, custom painting, interactions and animation.
- `x11.py` listens for window manager property and lifecycle events through a Qt socket notifier. It uses no input grabs, global input listeners, polling subprocesses or screen reservations.
