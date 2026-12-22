# Phase 3 verification · 23 December 2026

## Claude

A local status-line sample arrived during verification. Its observation time was 03:45 IST. The mode-0600 cache held 53% for five hours with reset at 07:50 IST on 23 December, and 16% weekly with reset at 12:30 IST on 24 December. Both parsed percentages and both epoch conversions matched the numeric snapshot. This verifies the adapter against the available sample. No independent /usage screen comparison or inference was performed.

The [status-line contract](https://code.claude.com/docs/en/statusline) supplies data after normal activity. An existing session with the bridge can keep supplying samples. Claude supports [settings reload](https://code.claude.com/docs/en/settings), but there is no verified passive method here for adding a receiver to an unconfigured session without changing its configuration. No settings were edited. The launcher now checks for existing custom commands before applying its per-session override. It does not merge commands.

## Herdr 0.9.5

Local evidence came from CLI help, the bundled skill, session list --json and api schema --json (protocol 22). The running default session reported one workspace, w1, with four Claude and three Codex agents. Working and idle were both observed. The work session was stopped. A live events.subscribe socket remained connected. No focus command was sent to a real session.

One asynchronous discovery process runs at startup and every 60 seconds by default. A session.snapshot read reconciles metadata per running session. The island subscribes to structural and pane status events, coalesces them for 200 ms and reconnects on discovery. Missing sockets invalidate activity. The discovery command has a three-second timeout and socket requests have 2.5-second deadlines. No pane output subscriptions, terminal reads, keystrokes, prompts, or session creation. Metadata remains in memory.

Herdr's blocked state covers questions and approvals. The schema supplies sequence counters but no last activity timestamp. Unknown states remain unknown. Explicit row clicks use agent.focus with the session-scoped pane ID. This switches Herdr context and can mark an agent seen. A disconnected subscription disables focus until reconnection.

## Checks

All 29 tests passed in one offscreen regression run, including seven new tests. A private Qt socket fixture covered event delivery, failure isolation, user clicks, shutdown and recovery. The live UI check used real Herdr data and quota fixtures. It showed four pages and one subscription. During five quiet seconds the process used 0.00020 CPU seconds. This short sample excludes discovery and is not a sustained-load benchmark. Prior [resource measurements](PHASE2.md) remain the baseline. No new dependencies.
