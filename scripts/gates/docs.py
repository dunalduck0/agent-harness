"""Run documentation checks and their regression tests."""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]

if __name__ == "__main__":
    check = subprocess.run(
        [sys.executable, str(ROOT / "scripts" / "checks" / "docs.py")],
        cwd=ROOT,
        check=False,
    )
    if check.returncode:
        raise SystemExit(check.returncode)
    raise SystemExit(
        subprocess.run(
            [sys.executable, "-m", "pytest", "-W", "error", "tests/docs"],
            cwd=ROOT,
            check=False,
        ).returncode
    )
