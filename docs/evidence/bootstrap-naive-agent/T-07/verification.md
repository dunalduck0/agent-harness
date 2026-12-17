# T-07 offline verification

Date: 2026-12-07

- Base at kickoff: `9a97b274bfcdd0b7e39bbfdfa7623c8646a76fc9`.
- Offline unit and integration suite: 44 passed with synthetic keys, temporary
  credential paths, a mocked HTTP transport and no live provider requests.
- Synthetic Windows DPAPI ciphertext was read in a later Python process and
  verified in both directions against PowerShell SecureString conversion.
- Fake CLI and fake-provider health were exercised locally. Concurrent isolated
  runs and metadata-only logs were tested using a temporary runtime directory.
- `test:integration` passed after the T-03 integration helper was merged.
  `test` passed after the T-01 scaffold follow-up, but does not yet include
  the T-07 unit tests; those were run directly.
- The full gate is blocked on the generated API documentation update, outside
  T-07 ownership.
- Copilot remains fail-closed. AC-6 and AC-9 are not established, including
  Groq's backend inference count. No live model call, real credential, account
  access, or benchmark was performed.
- Copilot process-only checks (`timeout_kills_child`,
  `copilot_usage_from_single_invocation`, and `usage_file_is_unique_and_cleaned`)
  are not claimed as passed because T-05 leaves the adapter fail-closed.
