"""Run each registered repository gate in a stable order."""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
GATES = ROOT / "scripts" / "gates"


def main() -> int:
    gates = sorted(GATES.glob("*.py"))
    if not gates:
        print("No gates are configured in scripts/gates.", file=sys.stderr)
        return 2

    for gate in gates:
        print(f"==> {gate.relative_to(ROOT)}", flush=True)
        result = subprocess.run(
            [sys.executable, str(gate)],
            cwd=ROOT,
            check=False,
        )
        if result.returncode:
            return result.returncode
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
