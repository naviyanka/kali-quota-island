# Phase 4 completion · 23 December 2026

## Desktop and settings

The compact pill, dashboard and embedded four-tab editor share the existing window. Both quota windows show local countdowns. Hidden rows reduce dashboard height. Reversing an animation blocks intermediate setup signals. The compact mode retains provider status colours, with a dot for stale data. The dashboard shows explicit states. See the [pill](screenshots/collapsed.png), [dashboard](screenshots/expanded.png) and [editor](screenshots/settings.png). Captures use only offscreen demo widgets.

Read-only XFCE and accessibility checks located the expanding separator at x=504–1366 in a 35 px panel. The requested x=860–1059 fits at that moment. Its space can shrink. On physical X11 a nonactivating, input-transparent probe measured (860,38) at 200×28 and (780,38) at 360×420. The editor opened and Escape returned to the pill without a desktop focus change. The overlay request also landed at y=38 under XFWM. No panel settings or screen reservations changed. Physical 144 Hz frame pacing was not measured.

## Verification and resources

- The single full offscreen run passed 37 tests, including eight new settings, validation, permission, lock, notification, recovery and shutdown checks. The prior Herdr reconnection fixture also passed.
- An isolated D-Bus notification receiver confirmed native notify-send delivery. No desktop alerts were sent to the user. Deduplication records attempts, so daemon failures may suppress a repeat.
- With three long-running CLI substitutes, the second launch exited and SIGTERM shut down the first in 32 ms with zero remaining test children. Sleep recovery used simulated elapsed time. No physical suspend, forced logout, network outage or live inference was needed.
- In composited 1920×1080 Xvfb/XFWM, startup focus, taskbar exclusion, activation changes, fullscreen hide/restore and 40 demo cycles passed. RSS at cycles 10/20/30/40 was 96,200/96,184/96,200/96,204 KiB. Short samples cannot establish leak-free operation.

| Demo idle | Wall seconds | CPU, one core | RSS KiB |
|---|---:|---:|---:|
| Collapsed | 9.68 | 0.009% | 95,492 |
| Expanded | 10.45 | 0.003% | 96,716 |

These measurements exclude live provider subprocesses. See [Phase 2](PHASE2.md) for earlier live subprocess cost.

## Focused security review

- Observed mode 0664 on a new configuration file before the change. New config and alert saves atomically replace files at 0600. Existing configuration is rewritten only on Apply. The Claude cache already uses a private temporary file. App startup sets umask 077.
- CLI arguments stay separate from data. No shell command is assembled from session names. The existing opt-in Claude wrapper quotes its fixed Python invocation. Herdr discovery now receives only selected environment keys and verifies the Unix peer UID before sending requests. Agent focus still requires an explicit click.
- Provider failures produce fixed labels. No raw command output, account identifiers, credential files or conversation content enter notification history or application logs. Agent keys hash the session, pane and kind. Alerts may be visible on the desktop. Users can disable them individually.
- The tools found through PATH and desktop session remain trusted. No new Python packages were installed. Qt, python-xlib and external CLIs depend on their upstream and distribution updates. This was a focused code review, not a dependency vulnerability scan.

## Deployment

A temporary home install, launcher help check and uninstall left no installed files. Desktop entries validated and a temporary 0.4.0 Debian package built successfully. No persistent install, XFCE changes, startup activation or remote push occurred.
