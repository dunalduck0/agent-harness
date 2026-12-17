"""Check local runtime versions without contacting a provider."""

import argparse
import re
import shutil
import subprocess
import sys
from pathlib import Path

from runtime import ROOT

POWERSHELL_REQUIREMENT = "PowerShell 7.6.10 or later in the 7.6.x series is required."


def _supported_powershell(version: str) -> bool:
    match = re.fullmatch(r"7\.6\.(\d+)", version)
    return match is not None and int(match.group(1)) >= 10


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
        print(POWERSHELL_REQUIREMENT, file=sys.stderr)
        return 1
    if result.returncode or not _supported_powershell(result.stdout.strip()):
        print(POWERSHELL_REQUIREMENT, file=sys.stderr)
        return 1
    if args.provider == "Groq":
        from providers.credentials import SETUP_MESSAGE, load_key
        from utils.errors import AgentError

        try:
            load_key()
        except AgentError:
            print(f"Agent.ProviderUnavailable: {SETUP_MESSAGE}", file=sys.stderr)
            return 1
        print("Local Groq prerequisites are ready; key validity is not verified.")
        return 0
    if args.provider != "Fake":
        print(
            f"{args.provider} prerequisite checks are not implemented.", file=sys.stderr
        )
        return 1
    print("Local Fake provider prerequisites are ready.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
