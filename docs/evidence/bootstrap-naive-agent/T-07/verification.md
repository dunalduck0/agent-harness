# T-07 offline verification

Date: 2026-12-16

- Base at kickoff: `9a97b274bfcdd0b7e39bbfdfa7623c8646a76fc9`.
- Offline unit and integration suite: 44 passed with synthetic keys, temporary
  credential paths, a mocked HTTP transport and no live provider requests.
- Synthetic Windows DPAPI ciphertext was read in a later Python process and
  verified in both directions against PowerShell SecureString conversion.
- Fake CLI, concurrent isolated runs, and metadata-only logs were exercised
  using a temporary runtime directory.
- `test:integration` passed: 3 fake CLI tests. `test` passed: 40 scaffold,
  helper, and feasibility tests. The full `check` passed at base
  `2a3dba49855b2acac25d62e7a9849e4c8a76fff6`.
- The current `scripts/gates/test.py` still does not collect `tests/unit/` or
  `tests/integration/`. The T-07 suite was run directly: 44 passed. T-01 is
  integrating the unit and fake-integration gates.
- Provider health preflight rejects the local PowerShell 7.6.11 installation;
  the plan pins 7.6.10. Groq health is not yet integrated by T-03.
- Copilot remains fail-closed. AC-6 and AC-9 are not established, including
  Groq's backend inference count. No live model call, real credential, account
  access, or benchmark was performed.
- Copilot process-only checks (`timeout_kills_child`,
  `copilot_usage_from_single_invocation`, and `usage_file_is_unique_and_cleaned`)
  are not claimed as passed because T-05 leaves the adapter fail-closed.
