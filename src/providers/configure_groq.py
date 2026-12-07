"""Interactive, current-user DPAPI credential setup."""

import argparse
import getpass
import os
import sys
import tempfile
from pathlib import Path
from typing import Callable

from providers.credentials import credential_path, protect, require_plain_path
from utils.errors import AgentError


def configure(
    path: Path,
    replace: bool,
    prompt: Callable[[str], str],
    encrypt: Callable[[bytes], bytes] = protect,
) -> None:
    require_plain_path(path)
    if path.exists() and not replace:
        raise AgentError(
            "ProviderUnavailable",
            "A Groq key is already configured. "
            r"Run .\setup.ps1 -Replace to replace it.",
        )
    key = prompt("Groq API key: ")
    if not key.strip():
        raise AgentError("ProviderUnavailable", "The key must not be empty.")
    encrypted = encrypt(key.encode("utf-16-le")).hex()
    path.parent.mkdir(parents=True, exist_ok=True)
    require_plain_path(path)
    name: str | None = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="x", encoding="ascii", dir=path.parent, delete=False
        ) as stream:
            name = stream.name
            stream.write(encrypted)
        require_plain_path(path)
        if replace:
            os.replace(name, path)
        else:
            os.link(name, path)
    finally:
        if name is not None:
            Path(name).unlink(missing_ok=True)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--replace", action="store_true")
    args = parser.parse_args()
    if not sys.stdin.isatty() or not sys.stderr.isatty():
        print("Setup requires an interactive terminal.", file=sys.stderr)
        return 1
    try:
        configure(credential_path(), args.replace, getpass.getpass)
    except AgentError as error:
        print(str(error), file=sys.stderr)
        return 1
    except (
        OSError,
        ValueError,
        UnicodeError,
        ImportError,
        KeyboardInterrupt,
        EOFError,
    ):
        print("Unable to configure the Groq key.", file=sys.stderr)
        return 1
    print("Groq key configured.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
