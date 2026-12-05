# T-03 local checks

- Nine helper pytest cases passed, including concurrent processes and Windows junction refusal.
- `pwsh -NoProfile -File scripts/run.ps1 check` passed against the T-01 scaffold, but its test gate currently runs only scaffold tests.
- `python -m mypy scripts/helpers` and Ruff checks passed.
- Locked setup failed downloading wheels with `HandshakeFailure`. The exact current lockfile versions, including pytest 8.3.5, were installed individually from the configured package feed. This does not verify the normal setup command or compatibility with the updated pytest 9.0.3 plan.
- A fake-only local health check, fixture seed, metadata log read, and owned run cleanup were exercised without model calls.
- The planned user-facing PowerShell filter arguments, provider-aware health checks, and gate integration require files outside this task's ownership.
