"""Run fake-process integration tests through the guarded test helper."""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
HELPER = ROOT / "scripts" / "helpers" / "test_integration.py"

if __name__ == "__main__":
    if not HELPER.is_file():
        print(
            "Integration test helper is unavailable: "
            "expected scripts/helpers/test_integration.py.",
            file=sys.stderr,
        )
        raise SystemExit(2)
    raise SystemExit(
        subprocess.run(
            [sys.executable, str(HELPER)],
            cwd=ROOT,
            check=False,
        ).returncode
    )
