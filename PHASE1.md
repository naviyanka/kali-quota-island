# Phase 1 completion report

23 December 2026 · Kali Rolling · Demo only

Implemented the Python/PyQt6 island, custom dashboard, bundled icons, six mock scenarios, XDG configuration, rotating local logs, launch script and verification tools. The initial Claude and Codex values are independent. The Herdr row is a static simulation. No provider authentication, credential reads, telemetry, network code, startup registration or desktop configuration changes were added.

## Verification

- Nine unittest cases passed, including percentage and timestamp validation, malformed configuration, missing and stale data, deadline rollover, countdown rounding, geometry across 101 animation positions, control actions, event-loop shutdown and 12 click/Escape cycles.
- Xvfb with XFWM at 1920×1080 confirmed 200×28 at (860,3), 360×420 at (780,3) and return to the starting bounds. The private desktop had no panel. On the host, the measured work area produces y=38 in the default below-panel mode. See [preflight](ASSESSMENT.md).
- Both compositor modes passed startup focus preservation, focus-loss collapse, fullscreen hiding and restoration, click expansion, Escape and right-click exit. X11 reported ABOVE, SKIP_TASKBAR and SKIP_PAGER. Without compositing the X shape matched the pill bounds.
- XFWM warned about an additional Qt STAYS_ON_TOP hint but honored ABOVE. Private-session logs also contained session manager and portal warnings. The virtual display used software rendering. Physical 144 Hz frame pacing and live panel stacking remain untested.
- [Collapsed](screenshots/collapsed.png), [expanded](screenshots/expanded.png), [warning](screenshots/warning.png), [exhausted](screenshots/exhausted.png), [offline](screenshots/offline.png), [stale](screenshots/stale.png) and [unknown](screenshots/unknown.png) images were rendered from the widget alone.

## Limitations and next steps

The gear shows current settings. Editing uses JSON and a restart. Compositor selection is checked at launch, so restart after changing the compositor. Outside-click collapse relies on activation changes. Clicking a nonactivating surface may leave the dashboard open. Escape requires focus, and hover deliberately avoids activation. Fullscreen suppression follows the active EWMH window across the desktop, including another monitor. Applications bypassing window management may not advertise fullscreen. The mock refresh timestamp is the time of the local check, including when simulating a failed provider. Countdown labels update every 15 seconds while open.

For Phase 2, first confirm authorized data sources and quota semantics for each provider. Define how to display last-known data and errors independently, and test timeouts, rate limits and expiry using fixtures. Keep any future I/O off the GUI thread. Validate multi-monitor behavior, real display frame pacing and accessible controls before wider use.

## Resource measurements

The stress script times the application process with process_time against monotonic wall time and reads VmRSS from /proc/self/status. CPU is a fraction of one logical core. RSS includes shared library pages. The X server and window manager are separate processes. These short idle samples do not include a full 60-second refresh interval.

| Composited X11 sample | Wall time | CPU | RSS |
|---|---:|---:|---:|
| Collapsed idle | 9.87 s | 0.009% | 85,436 KiB |
| Expanded idle | 10.45 s | 0.002% | 86,800 KiB |

All 150 cycles completed with the default 220 ms transition. RSS after cycles 10, 50, 100 and 150 was 86,676, 86,832, 86,872 and 86,892 KiB respectively. The final 50 cycles added 20 KiB net and fluctuated between 86,872 and 86,900 KiB at ten-cycle samples. This is consistent with a warm-up and small fluctuations, but does not establish zero growth or rule out a slow leak. An earlier 50-cycle run showed an 84 KiB increase from cycle 10 to 50. The longer run used the final direct painting path for intermediate animation frames.
