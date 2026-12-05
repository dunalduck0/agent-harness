"""Check local runtime versions without contacting a provider."""

import argparse
import shutil
import subprocess
import sys
from pathlib import Path

from runtime import ROOT


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--provider", choices=("Fake", "Copilot", "Groq"), default="Copilot"
    )
    args = parser.parse_args()
    if sys.version_info[:3] != (3, 12, 10):
        print("Python 3.12.10 is required.", file=sys.stderr)
        return 1
    try:
        executable = shutil.which("pwsh")
        if (
            not executable
            or Path(executable).resolve().is_relative_to(ROOT)
            or Path(executable).resolve().parent == Path.cwd().resolve()
        ):
            raise OSError("PowerShell executable not found outside the worktree")
        result = subprocess.run(
            [
                executable,
                "-NoProfile",
                "-Command",
                "$PSVersionTable.PSVersion.ToString()",
            ],
            capture_output=True,
            text=True,
            check=False,
            timeout=10,
        )
    except (OSError, subprocess.TimeoutExpired):
        print("PowerShell 7.6.10 is required.", file=sys.stderr)
        return 1
    if result.returncode or result.stdout.strip() != "7.6.10":
        print("PowerShell 7.6.10 is required.", file=sys.stderr)
        return 1
    if args.provider != "Fake":
        print(
            f"{args.provider} prerequisite checks are not implemented.", file=sys.stderr
        )
        return 1
    print("Local Fake provider prerequisites are ready.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
