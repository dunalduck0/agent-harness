"""Run offline integration tests, failing when none are available."""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def main(root: Path = ROOT) -> int:
    directory = root / "tests" / "integration"
    if not directory.is_dir():
        print(
            "Integration tests are not available: tests/integration.", file=sys.stderr
        )
        return 2
    result = subprocess.run(
        [sys.executable, "-m", "pytest", "tests/integration"],
        cwd=root,
        check=False,
    )
    if result.returncode == 5:
        print("No integration tests were collected.", file=sys.stderr)
    return result.returncode


if __name__ == "__main__":
    raise SystemExit(main())
