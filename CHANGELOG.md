# Changelog

## 0.1.1 · 23 December 2026

First public release, renamed from NVLabs AI Island to Kali Quota Island. Settings, cache and logs keep the original `nvlabs-ai-island` folder name, so existing settings still apply. Release numbers follow the v0.1.0 deployment tag. The 0.4.0 entry below was an internal phase number and was never published.

- Added hover to expand and leave to collapse, with short delays. Hover is now the default for new configurations.
- Added click to pin and click again to unpin. Escape unpins and collapses while the island has focus.
- Fixed an unresponsive island after a pinned dashboard was hidden by a fullscreen window.
- Kept settings open when the pointer leaves the window.
- Anchored the overlay above the XFCE panel and restored focus on collapse.
- Included the Claude status-line launcher in the Debian package.

## 0.4.0 · 23 December 2026

- Added editable layout, data, style and notification settings with immediate application and private atomic saves.
- Refined compact and expanded views, independent countdowns, Herdr paging and overflow.
- Added live desktop alerts, persistent deduplication, instance locking, suspend recovery and worker cancellation.
- Added user deployment scripts, launcher, disabled autostart template and optional Debian build.

## Earlier phases

- Phase 3 added local Herdr event subscriptions and verified the Claude status-line bridge.
- Phase 2 added live subscription adapters and independent background refresh.
- Phase 1 built the native animated island and demo scenarios.
