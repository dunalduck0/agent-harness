from __future__ import annotations

import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
TEST_GROUPS = (
    "tests/scaffold",
    "tests/helpers",
    "tests/feasibility",
    "tests/unit",
)


def collect_group(root: Path, group: str) -> int:
    if not (root / group).is_dir():
        print(f"Required test group is missing: {group}.", file=sys.stderr)
        return 2

    result = subprocess.run(
        [sys.executable, "-m", "pytest", "--collect-only", "-q", group],
        cwd=root,
        capture_output=True,
        text=True,
        check=False,
    )
    if result.stdout:
        print(result.stdout, end="")
    if result.stderr:
        print(result.stderr, end="", file=sys.stderr)
    if result.returncode == 5:
        print(f"No tests were collected from required group {group}.", file=sys.stderr)
        return 2
    return result.returncode


def main(root: Path = ROOT) -> int:
    for group in TEST_GROUPS:
        print(f"==> Collecting {group}", flush=True)
        result = collect_group(root, group)
        if result:
            return result

    return subprocess.run(
        [
            sys.executable,
            "-m",
            "pytest",
            "--cov=src",
            "--cov=scripts",
            "--cov-report=term-missing",
            *TEST_GROUPS,
        ],
        cwd=root,
        check=False,
    ).returncode


if __name__ == "__main__":
    raise SystemExit(main())
