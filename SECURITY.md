# Security Policy

## Supported versions

DOS is in early development (alpha). Security fixes are made on the `main` branch and included in the next release.

| Version | Supported |
|---------|-----------|
| `main` / latest release | ✅ |
| older releases | ❌ |

## Reporting a vulnerability

**Please do not report security vulnerabilities through public GitHub issues, pull requests or discussions.**

Report them privately instead:

1. **Preferred:** use GitHub's private reporting. Go to the [Security tab](https://github.com/learningdebunked/Dependency-OPS-Sentinel/security) and click **Report a vulnerability**.
2. **Or email** the maintainer at **poreddykapil@ieee.org** with the subject line `[DOS security]`.

Please include:

- a description of the issue and its impact
- steps to reproduce, or a proof of concept
- the affected version or commit
- any suggested fix, if you have one

## What to expect

- We aim to acknowledge reports within **3 business days**.
- We'll keep you updated as we investigate, and aim to release a fix within **30 days** for confirmed issues, depending on complexity.
- We'll credit you in the release notes unless you'd prefer to stay anonymous.

Please give us a reasonable chance to fix the issue before disclosing it publicly.

## Security model and safe deployment

DOS's defaults are designed for local use. The README's [Security section](README.md#-security) covers this in more detail.

- The API binds to `127.0.0.1`, and API-key authentication is **off** by default. Before exposing the API to a network, set `AUTH_ENABLED=true` and `AUTH_API_KEY`, and run it behind HTTPS.
- With `APP_ENV=production` the server refuses to start with unsafe settings.
- **Automated remediation is off by default** and has no built-in actions. Any remediation actions you register run with the permissions of the DOS process, so review them carefully and run DOS with the least privilege it needs.
- The `/ws/metrics` stream and dashboard pages are read-only and remain public even when authentication is enabled. Rate limiting is not implemented yet.

Reports about these documented limitations are still welcome if you find a way they can be abused.
