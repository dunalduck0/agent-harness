# T-02 verification

- The acceptance fixture suite exercises illegal imports, untracked TODOs, literal
  credential assignments, valid imports, relative imports, and safe diagnostics.
- `python -m pytest -W error tests/architecture -q`: 23 passed.
- `python -m mypy --explicit-package-bases src scripts`: passed.
- Ruff lint and format checks on the owned files: passed.
- `pwsh -NoProfile -File scripts/run.ps1 check`: passed against integration base
  `7d62652f7739a9d895ecab8188fafcca45cd7231`, including the T-01 mypy fix and
  the T-03 helper tests.
- Locked setup could not download from `files.pythonhosted.org` due to a TLS
  handshake failure. The exact locked versions were installed from the configured
  package mirror for offline verification, without changing the lockfile.
- Dynamic imports, computed secrets, non-Python files, and credentials without
  recognizable assignment names are not proven safe by these checks and require
  review.
