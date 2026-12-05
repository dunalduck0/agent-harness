"""Dispatch repository commands to their Python entry points."""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TARGETS = {
    "build",
    "check",
    "dev",
    "docs",
    "format",
    "health",
    "lint",
    "logs",
    "seed",
    "stop",
    "test",
    "test:integration",
    "typecheck",
}


def target_script(target: str) -> Path:
    if target == "check":
        return ROOT / "scripts" / "targets" / "check.py"
    if target == "build":
        return ROOT / "scripts" / "targets" / "build.py"
    if target in {"format", "lint", "typecheck", "test"}:
        return ROOT / "scripts" / "gates" / f"{target}.py"
    if target == "dev":
        return ROOT / "src" / "app" / "main.py"
    if target == "docs":
        return ROOT / "scripts" / "checks" / "docs_generate.py"
    return ROOT / "scripts" / "helpers" / f"{target.replace(':', '_')}.py"


def dispatch(target: str, arguments: list[str]) -> int:
    if target not in TARGETS:
        available = ", ".join(sorted(TARGETS))
        print(
            f"Unknown target '{target}'. Available targets: {available}.",
            file=sys.stderr,
        )
        return 2

    script = target_script(target)
    if not script.is_file():
        print(
            f"Target '{target}' is not available yet; expected "
            f"{script.relative_to(ROOT)}.",
            file=sys.stderr,
        )
        return 2

    return subprocess.run(
        [sys.executable, str(script), *arguments],
        cwd=ROOT,
        check=False,
    ).returncode


def main(argv: list[str] | None = None) -> int:
    arguments = list(sys.argv[1:] if argv is None else argv)
    if not arguments:
        print("A target is required.", file=sys.stderr)
        return 2
    return dispatch(arguments[0], arguments[1:])


if __name__ == "__main__":
    raise SystemExit(main())
