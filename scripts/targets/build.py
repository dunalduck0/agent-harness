"""Compile application modules without creating bytecode files."""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SOURCE_ROOT = ROOT / "src"


def main() -> int:
    sources = sorted(SOURCE_ROOT.rglob("*.py"))
    if not sources:
        print("No Python application modules were found in src/.", file=sys.stderr)
        return 2

    for source in sources:
        display_path = Path("src") / source.relative_to(SOURCE_ROOT)
        try:
            compile(source.read_bytes(), str(source), "exec")
        except SyntaxError as error:
            print(
                f"Syntax error in {display_path} at line {error.lineno}.",
                file=sys.stderr,
            )
            return 1
        except (OSError, UnicodeError) as error:
            print(
                f"Could not compile {display_path}: {type(error).__name__}.",
                file=sys.stderr,
            )
            return 1

    print(f"Compiled {len(sources)} Python source files without writing bytecode.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
