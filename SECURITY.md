# Security policy

## Supported versions

Only the latest release receives fixes.

## Report a vulnerability

Use [private vulnerability reporting](https://github.com/naviyanka/kali-quota-island/security/advisories/new). Do not open a public issue. Include the version, steps to reproduce and the impact. Remove tokens, account details and conversation text.

This is a volunteer project with no guaranteed response time.

## Security model

- The app runs as your desktop user and trusts that user's session, the `codex`, `claude`, `herdr` and `notify-send` programs on PATH, and the installed Qt and Python libraries.
- It opens no network connections itself. The provider CLIs use their own authentication and network access.
- It does not read credential files, prompts, conversations or terminal output.
- Provider errors become fixed labels. Raw CLI output is not logged.
- Provider processes receive a restricted environment. Herdr sockets must belong to the same user.

In scope: leaking account or conversation data, executing unintended commands, unsafe file permissions, and accepting data from another local user. Issues in the provider CLIs belong with their vendors.
