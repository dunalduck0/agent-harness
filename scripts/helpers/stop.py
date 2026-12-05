"""Remove inactive, owned runs only."""

import sys

from runtime import cleanup_runs


def main() -> int:
    try:
        print(f"Removed {cleanup_runs()} inactive run(s).")
    except (OSError, ValueError) as exc:
        print(f"Cleanup refused: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
