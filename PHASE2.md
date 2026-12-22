# Phase 2 · subscription monitoring

## Sources and security

- Codex 0.179.0 generated TypeScript bindings confirmed [account/rateLimits/read](https://developers.openai.com/codex/app-server/), optional excludeResetCreditDetails and the bucket and reset fields. The adapter uses initialize, initialized and one rate-limit read per check. It maps 300 and 10,080 minute windows by duration, keeps other windows separate and preserves the explicit ordinaryUsageAllowed flag. It makes no account identity, reset-credit redemption, token-activity or generation request.
- Claude Code 2.1.356 exposes auth status as JSON. Its help has no noninteractive subscription usage command. [Interactive /usage](https://code.claude.com/docs/en/commands) is available for user checks. [Status-line rate_limits](https://code.claude.com/docs/en/statusline) provides optional five_hour and seven_day windows after normal user activity. The optional launcher uses [per-session settings](https://code.claude.com/docs/en/cli-reference) and writes only those numeric quota fields and observation time. API billing, gateway spend and local token totals are excluded.
- Reviewed [CodexBar's Claude approaches](https://github.com/steipete/CodexBar/blob/main/docs/claude.md). No private OAuth endpoints, credential inspection, cookies or terminal scraping were used. No CLI settings or credential files were edited. The app uses a restricted child environment, local CLI authentication, discarded stderr, temporary Codex log directory, disabled app-server analytics and fixed error labels. No raw errors, account fields or status input go into application logs. CLI-internal session management remains under each CLI's control.
- Each provider has a separate worker, cooldown and failure schedule. Expiry and countdowns run locally every 15 seconds. Backoff is in memory and cannot recover HTTP headers the CLI omits. CLI access is bounded by a 15-second Codex response deadline and a 6-second Claude auth timeout. The Claude file is per desktop user, without account identifiers. See [launch and cache notes](README.md).

## Live verification · 23 December 2026 IST

The first authenticated Codex read matched both raw windows, 56% for five hours and 9% weekly. The Unix reset times converted to 23 December 08:02:54 and 29 December 21:00:37 IST. Ordinary included use was allowed. A subsequent desktop check showed 60% and 10%. No extra bucket was reported. These are point-in-time observations.

Claude reported a signed-in claude.ai session. No existing status line or sample was available. The live card correctly remained unavailable. The isolated bridge passed fixture checks including fractional usage, reset timestamps, missing windows, private permissions and exclusion of unrelated input. Real Claude percentages and comparison with /usage remain unverified. No inference was initiated to obtain a sample.

Physical X11 with compositing measured (860,38) at 200×28, (780,38) at 360×420 after a Qt-directed click, then the initial bounds after Escape. The probe disabled focus requests and external input to the test window. Desktop focus was preserved. No screenshots or global input injection. Normal focus behavior and fullscreen handling reuse [Phase 1 evidence](PHASE1.md).

## Tests and resource change

The combined offscreen run passed 21 of 22 cases. The 91% mock warning had acquired the live Critical label. After restoring the demo label the failing regression and threshold test both passed. All nine original and 13 new cases have passing results. No second full regression run.

A composited 1920×1080 Xvfb/XFWM run used live-mode workers with local fixtures to avoid further authenticated requests. The samples exclude a refresh cycle and child processes. CPU is percent of one core.

| Idle state | Seconds | CPU | RSS KiB | RSS change from Phase 1 |
|---|---:|---:|---:|---:|
| Collapsed | 10.78 | 0.0017% | 87,216 | +1,780 KiB |
| Expanded | 10.45 | 0.0195% | 88,232 | +1,432 KiB |

The initial real Codex check took 0.483 seconds and the Claude authentication check took 0.044 seconds. The physical live probe recorded 136,544 KiB peak child RSS via RUSAGE_CHILDREN. This is the largest child high-water mark, not combined application memory. The short samples cannot establish long-term CPU or memory behavior.
