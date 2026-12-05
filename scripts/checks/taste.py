"""Check Python comments and assignments for explicit hygiene violations."""

from __future__ import annotations

import ast
import io
import re
import sys
import tokenize
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
TODO = re.compile(r"\bTODO\b(?!\(TD-[0-9]{3}\))")
SECRET_NAME = re.compile(
    r"(?:^|_)(?:password|passwd|secret|secret_key|api_key|token|private_key)$",
    re.IGNORECASE,
)


def names(target: ast.expr) -> list[str]:
    if isinstance(target, ast.Name):
        return [target.id]
    if isinstance(target, ast.Attribute):
        return [target.attr]
    if isinstance(target, (ast.Tuple, ast.List)):
        return [name for item in target.elts for name in names(item)]
    return []


def main(root: Path) -> int:
    failed = False
    for directory in ("src", "scripts", "tests"):
        for path in sorted((root / directory).rglob("*.py")):
            try:
                text = path.read_text(encoding="utf-8")
                tree = ast.parse(text, filename=str(path))
                tokens = list(tokenize.generate_tokens(io.StringIO(text).readline))
            except (OSError, UnicodeError, SyntaxError, tokenize.TokenError) as error:
                print(
                    f"{path}: cannot inspect Python ({type(error).__name__}); "
                    "fix the file; see docs/design-docs/core-beliefs.md",
                    file=sys.stderr,
                )
                failed = True
                continue
            for token in tokens:
                if token.type == tokenize.COMMENT and TODO.search(token.string):
                    print(
                        f"{path}:{token.start[0]}: untracked TODO; "
                        "fix by adding TODO(TD-###); "
                        "see docs/design-docs/core-beliefs.md",
                        file=sys.stderr,
                    )
                    failed = True
            for node in ast.walk(tree):
                targets: list[ast.expr]
                value: ast.expr | None
                if isinstance(node, ast.Assign):
                    targets, value = node.targets, node.value
                elif isinstance(node, ast.AnnAssign):
                    targets, value = [node.target], node.value
                else:
                    continue
                if (
                    isinstance(value, ast.Constant)
                    and isinstance(value.value, (str, bytes))
                    and value.value
                    and any(
                        SECRET_NAME.search(name)
                        for target in targets
                        for name in names(target)
                    )
                ):
                    print(
                        f"{path}:{node.lineno}: literal secret assignment; "
                        "fix by loading credentials from configuration; "
                        "see docs/SECURITY.md",
                        file=sys.stderr,
                    )
                    failed = True
    return int(failed)


if __name__ == "__main__":
    raise SystemExit(main(Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT))
