# Preflight · 23 December 2026

Read-only checks on Kali Rolling 2026.4 as UID 1000. The sandbox denied desktop sockets. The approved host probe used xrandr, xdpyinfo, xfconf-query, xprop, xwininfo and a windowless QApplication.

- Python 3.14.10 imported PyQt6 6.12.0, Qt 6.11.2, Widgets and SVG. Qt initialized xcb. libxcb-cursor, libX11, python-xlib, Xvfb and xdotool are present. Offscreen Qt also initialized with DISPLAY and QT_QPA_PLATFORMTHEME unset.
- X11 eDP-1 runs at 1920×1080, 144 Hz, origin (0,0). Qt reports scale 1 and 96 logical DPI. Composite extension present and xfwm4 use_compositing true. The app checks compositor selection ownership at startup.
- Locked panel 1 spans 100%, configured size 34. X11 measures 1920×35 at (0,0). All four work areas and Qt availableGeometry report (0,35) with size 1920×1045.
- The proposed overlay occupies x=860–1059 and y=3–30, entirely within the panel. Plugin 11 is a variable tasklist followed by an expanding separator, system indicators and clock. The window tree does not expose individual GTK button rectangles. A clear centre cannot be guaranteed even if the separator currently fills it. Default below-panel placement uses (860,38) and expands to (780,38), clear of all panel items. Overlay is opt-in.
- No system or panel changes needed. No global Git author was returned, so milestone commits use a repository-independent per-command Codex identity.
