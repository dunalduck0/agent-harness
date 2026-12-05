"""Display validated metadata events."""

import argparse
import json
import sys

from runtime import filter_logs


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--since")
    parser.add_argument("--level")
    parser.add_argument("--request-id")
    parser.add_argument("--text")
    args = parser.parse_args()
    try:
        for event in filter_logs(
            since=args.since,
            level=args.level,
            request_id=args.request_id,
            text=args.text,
        ):
            print(json.dumps(event))
    except (OSError, ValueError, TypeError) as exc:
        print(f"Cannot read metadata logs: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
