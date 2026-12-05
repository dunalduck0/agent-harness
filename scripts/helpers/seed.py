"""Copy the committed harmless fixtures into this worktree."""

import os
import shutil
import sys

from runtime import ROOT, RUNTIME, _require_plain


def main() -> int:
    source = ROOT / "tests" / "fixtures" / "local"
    destination = RUNTIME / "fixtures"
    created = []
    try:
        for path in (RUNTIME, destination):
            if path.exists() or path.is_symlink():
                _require_plain(path)
            else:
                path.mkdir()
        _require_plain(source)
        for fixture in source.iterdir():
            _require_plain(fixture)
            if not fixture.is_file():
                raise ValueError(f"Not a fixture file: {fixture}")
            target = destination / fixture.name
            flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL
            with fixture.open("rb") as source_stream:
                descriptor = os.open(target, flags, 0o600)
                created.append(target)
                try:
                    with os.fdopen(descriptor, "wb") as target_stream:
                        shutil.copyfileobj(source_stream, target_stream)
                except OSError:
                    target.unlink()
                    created.remove(target)
                    raise
    except (OSError, ValueError) as exc:
        for path in created:
            _require_plain(path)
            path.unlink()
        print(f"Cannot seed fixtures: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
