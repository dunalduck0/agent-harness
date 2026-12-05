from __future__ import annotations

import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]

if __name__ == "__main__":
    audit = subprocess.run(
        [sys.executable, str(ROOT / "scripts" / "checks" / "dependency_audit.py")],
        cwd=ROOT,
        check=False,
    )
    if audit.returncode:
        raise SystemExit(audit.returncode)
    raise SystemExit(
        subprocess.run(
            [sys.executable, "-m", "pytest", "tests/ci"], cwd=ROOT, check=False
        ).returncode
    )
