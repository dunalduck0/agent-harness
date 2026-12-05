# T-04 verification

- The locked setup failed because the package CDN returned a TLS handshake failure; the scaffold gate consequently could not load Ruff.
- OSV refresh completed for all 25 locked registry packages. The offline audit rejected pytest 8.3.5 because OSV returned GHSA-6w46-j5rx-g56g and PYSEC-2026-1845.
- All eight T-04 pytest cases passed after installing the exact locked versions from the configured package mirror. This does not verify the normal locked setup.
- The quality date check passed; the generated documentation was unchanged by a second generation.
- The pinned Ruff 0.11.13 executable passed lint and format checks for T-04 Python files.
- The default mypy command detected duplicate `dependency_audit` modules; `mypy --explicit-package-bases src scripts` passed. The shared typecheck gate requires an out-of-scope correction.
- GitHub Actions execution and Windows runner firewall enforcement remain unverified locally.
