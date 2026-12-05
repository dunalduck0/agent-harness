"""Check statically visible imports between application layers."""

from __future__ import annotations

import ast
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
LAYERS = ("types", "config", "repo", "service", "runtime", "ui")
PACKAGES = {"agent", "providers", "utils", "app"}


def allowed(source: tuple[str, ...], target: tuple[str, ...]) -> bool:
    if not target or target[0] not in PACKAGES:
        return True
    if source[0] == "app":
        return target[0] == "providers" or (
            target[0] == "agent" and len(target) > 1 and target[1] in {"runtime", "ui"}
        )
    if source[0] == "utils":
        return target[0] == "utils"
    if source[0] == "providers":
        return target[0] in {"providers", "utils"}
    if target[0] == "utils":
        return True
    if target[0] == "providers":
        return len(source) > 1 and source[1] in {"service", "runtime", "ui"}
    if target[0] != "agent":
        return False
    if len(source) < 2 or source[1] not in LAYERS:
        return False
    if len(target) < 2 or target[1] not in LAYERS:
        return False
    return LAYERS.index(target[1]) <= LAYERS.index(source[1])


def imports(
    tree: ast.AST, module: tuple[str, ...], is_package: bool
) -> list[tuple[int, tuple[str, ...]]]:
    result: list[tuple[int, tuple[str, ...]]] = []
    package = module if is_package else module[:-1]
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            result.extend(
                (node.lineno, tuple(alias.name.split("."))) for alias in node.names
            )
        elif isinstance(node, ast.ImportFrom):
            if node.level:
                up = node.level - 1
                if node.level > len(package):
                    result.append((node.lineno, ("<invalid-relative-import>",)))
                    continue
                base = package[: len(package) - up]
            else:
                base = ()
            if node.module:
                base += tuple(node.module.split("."))
            if base in {("agent",), ("app",), ("providers",), ("utils",)}:
                result.extend(
                    (node.lineno, base + (alias.name,)) for alias in node.names
                )
            else:
                result.append((node.lineno, base))
    return result


def main(root: Path) -> int:
    source_root = root / "src"
    failed = False
    for path in sorted(source_root.rglob("*.py")):
        parts = path.relative_to(source_root).with_suffix("").parts
        if not parts or parts[0] not in PACKAGES:
            continue
        is_package = parts[-1] == "__init__"
        module = parts[:-1] if is_package else parts
        try:
            tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
        except (OSError, UnicodeError, SyntaxError) as error:
            print(
                f"{path}: cannot parse Python ({type(error).__name__}); "
                "fix the file; see ARCHITECTURE.md",
                file=sys.stderr,
            )
            failed = True
            continue
        for line, target in imports(tree, module, is_package):
            if target == ("<invalid-relative-import>",) or not allowed(module, target):
                print(
                    f"{path}:{line}: forbidden import {'.'.join(target)}; "
                    "fix the dependency direction; see ARCHITECTURE.md",
                    file=sys.stderr,
                )
                failed = True
    return int(failed)


if __name__ == "__main__":
    raise SystemExit(main(Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT))
