# T-04 verification

- The locked setup failed because the package CDN returned a TLS handshake failure; the scaffold gate consequently could not load Ruff.
- OSV refresh completed for all 25 locked registry packages. The offline audit rejected pytest 8.3.5 because OSV returned GHSA-6w46-j5rx-g56g and PYSEC-2026-1845.
- All eight T-04 pytest cases passed after installing the exact locked versions from the configured package mirror. This does not verify the normal locked setup.
- The quality date check passed; the generated documentation was unchanged by a second generation.
- The pinned Ruff 0.11.13 executable passed lint and format checks for T-04 Python files.
- After integrating the T-01 shared typecheck fix, the normal typecheck, lint, format, and build targets passed; the combined scaffold and helper suite passed 25 tests.
- After integrating that fix, the full gate still rejected the unchanged pytest 8.3.5 lock for the recorded advisories; the audit remains enabled.
- [Windows CI run](https://github.com/dunalduck0/agent-harness/actions/runs/47506625029) passed locked installation and the offline gate with the system-wide outbound firewall rule.
- With the approved feed configured as `UV_DEFAULT_INDEX`, locked setup succeeded using pytest 9.0.3. The refreshed OSV snapshot covered 26 packages and the offline audit passed.
- All locked distribution SHA-256 hashes matched the corresponding PyPI release metadata when independently checked on 2026-12-05; this one-time check is not an ongoing provenance guarantee.
- The complete gate passed: 23 architecture tests, nine CI tests, 28 scaffold/helper tests, lint, formatting, and strict mypy. Two consecutive documentation generations produced identical output.
