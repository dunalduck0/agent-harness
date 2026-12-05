# T-04 verification

- The locked setup failed because the package CDN returned a TLS handshake failure; the scaffold gate consequently could not load Ruff.
- OSV refresh completed for all 25 locked registry packages. The offline audit rejected pytest 8.3.5 because OSV returned GHSA-6w46-j5rx-g56g and PYSEC-2026-1845.
- The CI test functions were exercised directly with Python's standard library because pytest could not be installed. The stale date, malformed snapshot, incomplete coverage, advisory reporting, workflow triggers, and deterministic generation checks passed.
- The quality date check passed; the generated documentation was unchanged by a second generation.
- The pinned Ruff 0.11.13 executable passed lint and format checks for T-04 Python files.
- GitHub Actions execution and Windows runner firewall enforcement remain unverified locally.
