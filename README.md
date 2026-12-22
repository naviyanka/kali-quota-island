<p align="center"><img src="docs/logo.svg" width="320" alt="Kali Quota Island logo"></p>

<h1 align="center">Kali Quota Island</h1>

<p align="center">Claude Code and Codex subscription quotas, plus Herdr agent activity, in a small island at the top of your XFCE desktop.</p>

<p align="center">
<img src="https://img.shields.io/badge/platform-Linux%20%C2%B7%20X11-34496B" alt="Platform: Linux on X11">
<img src="https://img.shields.io/badge/tested%20on-XFCE%204.20-34496B" alt="Tested on XFCE 4.20">
<img src="https://img.shields.io/badge/tested%20with-Python%203.14-34496B" alt="Tested with Python 3.14">
<img src="https://img.shields.io/badge/UI-PyQt6-34496B" alt="Built with PyQt6">
</p>

![Collapsed island in an XFCE top panel, simulated data](docs/screenshots/panel-collapsed.png)

> Independent community project. Not affiliated with or endorsed by Kali Linux, OffSec, Anthropic, OpenAI or Herdr. Product names belong to their owners.

## Features

- Five-hour and weekly usage for Claude Code and Codex, with reset countdowns.
- Live Herdr sessions and agents. Click an agent to focus its pane.
- Expands on hover, pins on click, and hides for fullscreen windows.
- Desktop alerts for quota thresholds, resets and agents that need input.
- Built-in settings for layout, data, style and alerts.
- Clear stale, offline and unknown states instead of guessed numbers.
- Demo mode that calls no provider CLI.

## Screenshots

All screenshots show the real application running with **simulated data**, marked by its Demo badge. They were captured on an isolated virtual XFCE desktop.

| Dashboard | Settings |
|---|---|
| ![Expanded quota dashboard, simulated data](docs/screenshots/dashboard.png) | ![Settings, Layout tab, in demo mode](docs/screenshots/settings.png) |

| Quota warning (simulated) | Quota exhausted (simulated) |
|---|---|
| ![Both providers in the warning state, simulated data](docs/screenshots/warning.png) | ![Both providers exhausted, simulated data](docs/screenshots/exhausted.png) |

**Herdr activity (simulated)**

<img src="docs/screenshots/herdr.png" width="344" alt="Herdr section with one working and one idle agent, simulated data">

## Requirements

| | Tested | Not tested |
|---|---|---|
| Distribution | Kali Rolling 2026.4 | Other distributions, including Debian and Ubuntu |
| Desktop | XFCE 4.20 with XFWM | GNOME, KDE Plasma and others |
| Display | X11, one 1920×1080 monitor at scale 1 | Wayland, multiple physical monitors |
| Python | 3.14 with PyQt6 6.12 and python-xlib | Older versions |

Install the system packages:

```sh
sudo apt install python3-pyqt6 python3-pyqt6.qtsvg python3-xlib libnotify-bin
```

Qt also needs its xcb platform plugin and libxcb-cursor. Live data was tested with codex 0.179.0, claude 2.1.356 and herdr 0.9.5 on PATH. Each one is optional, and demo mode needs none of them.

## Install

Choose one method. Neither enables login startup.

**Debian package.** Download the `.deb` and `SHA256SUMS` from [Releases](https://github.com/naviyanka/kali-quota-island/releases), then run:

```sh
sha256sum -c SHA256SUMS
sudo apt install ./kali-quota-island_0.1.1_all.deb
```

**User install from source.** The installer refuses to overwrite existing files.

```sh
git clone https://github.com/naviyanka/kali-quota-island.git
cd kali-quota-island
./install.sh
```

Start it from the application menu or run `kali-quota-island`. A user install puts the command in `~/.local/bin`. To try it without installing:

```sh
./launch.sh --demo              # Simulated data
./launch.sh --scenario warning  # normal, warning, exhausted, offline, stale or unknown
```

See [DEPLOYMENT.md](DEPLOYMENT.md) for login startup and updates.

### Uninstall

Quit the island first by right-clicking it.

```sh
sudo apt remove kali-quota-island  # Debian package
./uninstall.sh                    # User install, from the same source version
```

Settings, cache and logs stay in `~/.config`, `~/.cache` and `~/.local/state`, each under `nvlabs-ai-island`, the project's original name. If you enabled login startup, also delete `~/.config/autostart/kali-quota-island.desktop`.

## Use

| Action | Result |
|---|---|
| Hover | Expands after a short delay without taking focus. Leaving collapses it |
| Click | Pins it open and takes focus. Click again to unpin |
| Escape | Unpins and collapses while the island has focus. Unsaved settings are discarded |
| Gear | Opens settings, which stay open when the pointer leaves |
| Right-click | Quits |

With hover turned off, click expands and collapses.

**Automatic refresh** runs every 300 seconds by default. Each provider refreshes independently, with a 30-second minimum. Failed checks back off for up to an hour, or your refresh interval if that is longer. The Refresh button respects the same waits. Countdowns update locally.

## Connect your tools

### Codex

Sign in to the Codex CLI with your ChatGPT account. No other setup is needed. The app starts a short-lived local `codex app-server`, reads the subscription limits and closes it. It sends no prompts.

### Claude Code

Claude Code only reports subscription limits through its status line, after a normal response. Start Claude from your project directory with the included launcher:

```sh
~/kali-quota-island/claude-with-island          # Source checkout
/usr/lib/kali-quota-island/claude-with-island   # Debian package
```

This sets a quota-only status line for that session. It does not edit your Claude settings, and it stops if you already have a custom status line. The island picks up the sample on its next refresh. Until then, Claude shows N/A.

Samples expire at reset or after one hour. Refresh cannot make Claude produce a new one. Delete `~/.cache/nvlabs-ai-island/claude.json` before switching accounts.

### Herdr

Local [Herdr](https://herdr.dev) sessions appear automatically.

- Scroll, or click the Herdr header, to move through agents and sessions.
- Click an agent to focus its pane inside Herdr. This can mark a completed agent as seen.
- Working, Idle, Input needed and Completed come from Herdr. The right column shows quota availability, which stays Unknown unless the provider confirms it.

Hide the section in settings to stop Herdr monitoring.

## Configuration

Use the gear, or edit `~/.config/nvlabs-ai-island/config.json` while the app is stopped. An invalid file is left alone and defaults are used.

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

`overlay` places the island on top of the panel and can cover panel items. `below` keeps it under the panel. XDG_CONFIG_HOME, XDG_CACHE_HOME and XDG_STATE_HOME are honoured when absolute.

## Architecture

```mermaid
flowchart LR
  codex[Codex CLI] -->|local app-server| live[live.py]
  claude[Claude status line] --> bridge[claude_status.py] -->|cached sample| live
  live --> monitor[monitor.py]
  herdr[Herdr sockets] --> activity[herdr.py]
  monitor --> window[window.py]
  activity --> window
  window --> dashboard[dashboard.py]
  window --> alerts[alerts.py]
```

| File in `island/` | Role |
|---|---|
| `live.py`, `claude_status.py` | Provider adapters and status-line filter |
| `monitor.py` | Background refresh, backoff and expiry |
| `herdr.py` | Session discovery, events and agent focus |
| `window.py`, `dashboard.py`, `motion.py`, `settings.py` | Interaction, painting, animation and settings |
| `x11.py` | Fullscreen detection and focus restoration, without input grabs |
| `alerts.py`, `config.py`, `providers.py` | Notifications, validated settings, quota model and demo data |

Development records: [preflight](ASSESSMENT.md), phases [1](PHASE1.md), [2](PHASE2.md), [3](PHASE3.md) and [4](PHASE4.md).

## Privacy and security

- The app has no telemetry and opens no network connections itself. The provider CLIs do their own networking and authentication.
- It does not read credential files, prompts, conversations or terminal output.
- The Claude cache holds only percentages, reset times and observation time. It is readable only by you.
- Alert history holds threshold, reset and agent state metadata, with hashed agent identifiers. Logs record startup, shutdown and configuration or notification problems.
- Desktop notifications can be visible to people near your screen. You can turn off each type.

Report vulnerabilities privately as described in [SECURITY.md](SECURITY.md).

## Known limitations

- Overlay placement is fixed. A long window list can run underneath the island.
- Escape needs focus, so it does nothing while the dashboard is open from hover alone.
- Fullscreen on any monitor hides the island. Position follows the primary monitor.
- Restart the app after turning the compositor on or off.
- Claude figures are only as recent as the last response in a session started with the launcher.
- Provider CLI updates can change the data the app relies on.

## Contributing

Bug reports, fixes and results from other desktops are welcome. See [CONTRIBUTING.md](CONTRIBUTING.md) and the [changelog](CHANGELOG.md).

## License

Copyright © 2026 naviyanka. Licensed under the [GNU General Public License v3.0 or later](LICENSE). There is no warranty.

PyQt6 (GPL v3) and python-xlib (LGPL v2.1 or later) are installed separately and keep their own licenses. The bundled icons and logo were drawn for this project.
