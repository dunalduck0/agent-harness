# Python and tooling reference

Owner: @meiyang_microsoft
Last verified: 2026-12-05

Python 3.12.10 and uv 0.6.8 are prerequisites. Run `uv sync --locked --all-groups --no-python-downloads` to install the committed lock into the local `.venv`; this step may access the package registry. The normal check is offline and does not resolve or install packages.

The lock uses the approved Microsoft PyPI feed. Set `$env:UV_DEFAULT_INDEX = 'https://packagefeedproxy.microsoft.io/pypi/simple'` before setup so isolated build dependencies use the same feed; CI sets this explicitly. Feed access is required and may depend on the execution environment.

The direct dependencies and development tools are pinned in `pyproject.toml`; `uv.lock` records transitive versions. `python-advisories.json` is a versioned OSV.dev PyPI query snapshot for every registry package and exact version in the lock, not a guarantee of absence of unknown vulnerabilities. Auditing the approved feed by PyPI name and version assumes it provides the corresponding PyPI releases; the audit does not authenticate artifact provenance. The offline gate fails for missing, malformed, incomplete or vulnerable snapshots. Refresh with `python scripts/checks/dependency_audit.py --refresh` only when network access is intended. Review any findings and the snapshot before committing it.

The weekly workflow refreshes a candidate snapshot as a downloadable artifact; it does not change a branch. A maintainer must review and commit the candidate for normal offline checks to use it. A refresh error fails the workflow. The weekly workflow also fails when the quality verification date is older than seven days.

Sources: [uv documentation](https://docs.astral.sh/uv/), [OSV API](https://google.github.io/osv.dev/api/), and the committed lock.
