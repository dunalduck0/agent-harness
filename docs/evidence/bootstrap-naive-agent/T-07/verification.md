# T-07 offline verification

Date: 2026-12-16

- Base at kickoff: `9a97b274bfcdd0b7e39bbfdfa7623c8646a76fc9`.
- Latest integration base verified: `10044339b73a35a7ef37242f5710d90ab5ef67fe`.
- `pwsh -NoProfile -File scripts/run.ps1 check` passed on the reconciled
  branch: 23 architecture tests, 9 maintenance tests, 20 documentation tests,
  98 unit-gate tests (including all 41 T-07 unit tests), 3 fake integration
  tests, formatting, lint, and strict typecheck across 39 source files.
- `pwsh -NoProfile -File scripts/run.ps1 dev -Message 'Hello' -Provider Fake`
  returned `Hello` with exit code 0. No network access was used. The runtime
  cleanup target was run afterward.
- Synthetic Windows DPAPI ciphertext was read in a later Python process and
  verified in both directions against PowerShell SecureString conversion.
- Fake CLI, concurrent isolated runs, and metadata-only logs were exercised
  using a temporary runtime directory.
- Groq health preflight passed on PowerShell 7.6.11 with a synthetic
  environment key; it validates local credential availability only and makes
  no provider request.
- Copilot remains fail-closed. AC-6 and AC-9 are not established, including
  Groq's backend inference count. No live model call, real credential, account
  access, or benchmark was performed.
- Copilot process-only checks (`timeout_kills_child`,
  `copilot_usage_from_single_invocation`, and `usage_file_is_unique_and_cleaned`)
  are not claimed as passed because T-05 leaves the adapter fail-closed.
