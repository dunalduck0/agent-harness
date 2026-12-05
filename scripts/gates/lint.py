from __future__ import annotations

import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
TASTE_CHECKER = ROOT / "scripts" / "checks" / "taste.py"


def main() -> int:
    if not TASTE_CHECKER.is_file():
        print(
            "Custom taste checker is missing: expected scripts/checks/taste.py.",
            file=sys.stderr,
        )
        return 2

    ruff = subprocess.run(
        [sys.executable, "-m", "ruff", "check", "."],
        cwd=ROOT,
        check=False,
    )
    if ruff.returncode:
        return ruff.returncode

    return subprocess.run(
        [sys.executable, str(TASTE_CHECKER)],
        cwd=ROOT,
        check=False,
    ).returncode


if __name__ == "__main__":
    raise SystemExit(main())
