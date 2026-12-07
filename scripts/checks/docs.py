"""Check the repository knowledge base without changing generated files."""

from __future__ import annotations

import argparse
import re
import runpy
import sys
from datetime import date
from pathlib import Path
from urllib.parse import unquote, urlsplit

ROOT = Path(__file__).resolve().parents[2]
LINK_START = re.compile(r"(?<!!)\[[^\]]+\]\(")
REFERENCE = re.compile(r"(?m)^ {0,3}\[([^\]]+)\]:\s*(<[^>\n]+>|[^\s]+)")
REFERENCE_USE = re.compile(r"(?<!!)\[([^\]]+)\](?:\[([^\]]*)\])?(?![:(\[])")
PLAN_SECTIONS = {
    "Context for implementers",
    "Stack",
    "Command targets",
    "Design",
    "Harness and waves",
    "Tasks",
    "Traceability",
    "Human approvals and human-only steps",
    "Risks & rollback",
    "Decision log",
    "Progress log (append-only)",
    "Outcome",
}


def report(path: Path, rule: str, fix: str, documentation: str) -> None:
    print(f"{path}: {rule}; fix: {fix}; see {documentation}", file=sys.stderr)


def markdown_without_code(text: str) -> str:
    text = re.sub(r"(?ms)^ {0,3}(`{3,}|~{3,}).*?^\s*\1\s*$", "", text)
    return re.sub(r"`[^`\n]*`", "", text)


def inline_links(text: str) -> list[str]:
    result: list[str] = []
    for match in LINK_START.finditer(text):
        start = match.end()
        if text[start : start + 1] == "<":
            end = text.find(">", start + 1)
            if end != -1 and "\n" not in text[start:end]:
                result.append(text[start + 1 : end])
            continue
        depth = 0
        destination: list[str] = []
        index = start
        while index < len(text):
            char = text[index]
            if char == "\\" and index + 1 < len(text):
                index += 1
                destination.append(text[index])
            elif char == "(":
                depth += 1
                destination.append(char)
            elif char == ")":
                if depth == 0:
                    result.append("".join(destination))
                    break
                depth -= 1
                destination.append(char)
            elif char.isspace():
                if depth == 0:
                    result.append("".join(destination))
                break
            else:
                destination.append(char)
            index += 1
    return result


def links(text: str) -> list[str]:
    definitions = {
        " ".join(match.group(1).split()).casefold(): match.group(2).strip("<>")
        for match in REFERENCE.finditer(text)
    }
    without_definitions = REFERENCE.sub("", text)
    result = inline_links(text)
    for match in REFERENCE_USE.finditer(without_definitions):
        label = " ".join((match.group(2) or match.group(1)).split()).casefold()
        if label in definitions:
            result.append(definitions[label])
    return result


def planned_paths(root: Path, plans: list[Path]) -> set[Path]:
    pending: set[Path] = set()
    for plan in plans:
        text = plan.read_text(encoding="utf-8")
        completed = set(re.findall(r"(?m)^- .*?\b(T-\d+)\s+DONE\b", text))
        tasks = re.split(r"(?m)^### (T-\d+):[^\n]*\n", text)
        for task_id, card in zip(tasks[1::2], tasks[2::2], strict=True):
            if task_id in completed:
                continue
            owns = re.search(r"(?m)^- \*\*Owns:\*\* (.+)$", card)
            if owns:
                for item in re.findall(r"`([^`]+)`", owns.group(1)):
                    if "*" not in item:
                        pending.add((root / item).resolve())
    return pending


def is_planned(path: Path, pending: set[Path]) -> bool:
    return any(path == item or item in path.parents for item in pending)


def heading_anchors(text: str) -> set[str]:
    anchors: set[str] = set()
    counts: dict[str, int] = {}
    for heading in re.findall(r"(?m)^ {0,3}#{1,6}\s+(.+?)\s*#*\s*$", text):
        heading = re.sub(r"<[^>]*>", "", heading).lower()
        slug = re.sub(r"[^\w\- ]", "", heading).replace(" ", "-")
        count = counts.get(slug, 0)
        counts[slug] = count + 1
        anchors.add(f"{slug}-{count}" if count else slug)
    return anchors


def check_links(root: Path, paths: list[Path], pending: set[Path]) -> bool:
    failed = False
    for path in paths:
        text = markdown_without_code(path.read_text(encoding="utf-8"))
        for link in links(text):
            url = urlsplit(link)
            if url.scheme or url.netloc:
                continue
            target = (path.parent / unquote(url.path)).resolve() if url.path else path
            if not target.exists() and not is_planned(target, pending):
                report(
                    path,
                    f"broken link {link}",
                    "restore or correct the link",
                    "docs/PLANS.md",
                )
                failed = True
            elif (
                target.is_file()
                and target.suffix.lower() == ".md"
                and url.fragment
                and unquote(url.fragment)
                not in heading_anchors(
                    markdown_without_code(target.read_text(encoding="utf-8"))
                )
            ):
                report(
                    path,
                    f"broken link anchor {link}",
                    "correct the anchor",
                    "docs/PLANS.md",
                )
                failed = True
    return failed


def check_indexes(root: Path) -> bool:
    failed = False
    for directory in ("design-docs", "product-specs", "references", "generated"):
        folder = root / "docs" / directory
        index = folder / "index.md"
        if not index.is_file():
            report(index, "missing index", "create the index", "docs/PLANS.md")
            failed = True
            continue
        indexes = {path.parent: path for path in folder.rglob("index.md")}
        indexed: dict[Path, set[Path]] = {}
        for directory_path, index_path in indexes.items():
            indexed[directory_path] = {
                (directory_path / unquote(urlsplit(link).path)).resolve()
                for link in links(
                    markdown_without_code(index_path.read_text(encoding="utf-8"))
                )
                if not urlsplit(link).scheme and urlsplit(link).path
            }
        for path in sorted(folder.rglob("*")):
            if not path.is_file() or path == index:
                continue
            parent = path.parent
            if path.name == "index.md":
                parent = parent.parent
            while parent not in indexes and parent != folder:
                parent = parent.parent
            if path.resolve() not in indexed[parent]:
                report(
                    indexes[parent],
                    f"missing index entry for {path.relative_to(parent)}",
                    "add a link",
                    "docs/PLANS.md",
                )
                failed = True
    return failed


def check_metadata(root: Path, today: date) -> bool:
    failed = False
    for path in [root / "ARCHITECTURE.md", *(root / "docs").glob("*.md")]:
        text = path.read_text(encoding="utf-8")
        if not re.search(r"(?m)^Owner:\s*\S+", text):
            report(path, "missing owner", "add an owner", "docs/PLANS.md")
            failed = True
        match = re.search(r"(?m)^Last verified:\s*(\S+)", text)
        try:
            verified = date.fromisoformat(match.group(1)) if match else None
        except ValueError:
            verified = None
        if verified is None or verified > today or (today - verified).days > 90:
            report(
                path,
                "invalid or stale verification date",
                "verify and update the date",
                "docs/PLANS.md",
            )
            failed = True
    agents = root / "AGENTS.md"
    if len(agents.read_text(encoding="utf-8").splitlines()) > 120:
        report(agents, "AGENTS.md exceeds 120 lines", "shorten the file", "AGENTS.md")
        failed = True
    return failed


def check_plans(plans: list[Path]) -> bool:
    failed = False
    for path in plans:
        text = markdown_without_code(path.read_text(encoding="utf-8"))
        sections = set(re.findall(r"(?m)^## (.+?)\s*$", text))
        for section in sorted(PLAN_SECTIONS - sections):
            report(
                path,
                f"missing plan section {section}",
                "restore the section",
                "docs/PLANS.md",
            )
            failed = True
    return failed


def table_domains(text: str) -> set[str]:
    match = re.search(
        r"(?m)^\| Domain \|[^\n]*\n\|[-| :]+\|\s*\n((?:\|[^\n]*\n)+)", text
    )
    if not match:
        raise ValueError("domain table missing or malformed")
    return {row.split("|")[1].strip().lower() for row in match.group(1).splitlines()}


def check_domains(root: Path) -> bool:
    architecture = root / "ARCHITECTURE.md"
    quality = root / "docs" / "QUALITY_SCORE.md"
    try:
        actual = table_domains(architecture.read_text(encoding="utf-8"))
        expected = table_domains(quality.read_text(encoding="utf-8"))
    except ValueError as error:
        report(
            quality,
            f"domain consistency: {error}",
            "restore domain tables",
            "ARCHITECTURE.md",
        )
        return True
    if actual != expected:
        report(
            quality,
            f"domain consistency mismatch: {sorted(actual)} != {sorted(expected)}",
            "align domains",
            "ARCHITECTURE.md",
        )
        return True
    return False


def check_generated(root: Path) -> bool:
    path = root / "docs" / "generated" / "api.md"
    generator = root / "scripts" / "checks" / "docs_generate.py"
    try:
        namespace = runpy.run_path(str(generator))
        generate = namespace["generate"]
        generate.__globals__["ROOT"] = root
        expected = generate()
        actual = path.read_text(encoding="utf-8")
    except (OSError, UnicodeError, SyntaxError, KeyError, ValueError) as error:
        report(
            path,
            f"generated docs check failed: {error}",
            "repair the generator",
            "docs/generated/index.md",
        )
        return True
    if actual != expected:
        report(
            path,
            "generated documentation is stale",
            "run the docs target",
            "docs/generated/index.md",
        )
        return True
    return False


def main(root: Path, today: date) -> int:
    plans = sorted((root / "docs" / "exec-plans").glob("*/*.md"))
    paths = sorted(root.glob("*.md")) + sorted((root / "docs").rglob("*.md"))
    try:
        pending = planned_paths(root, plans)
        failures = [
            check_links(root, paths, pending),
            check_indexes(root),
            check_metadata(root, today),
            check_plans(plans),
            check_domains(root),
            check_generated(root),
        ]
    except (OSError, UnicodeError) as error:
        report(
            root,
            f"documentation read error: {error}",
            "restore readable files",
            "docs/PLANS.md",
        )
        return 1
    return int(any(failures))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", nargs="?", type=Path, default=ROOT)
    parser.add_argument("--today", type=date.fromisoformat, default=date.today())
    args = parser.parse_args()
    raise SystemExit(main(args.root.resolve(), args.today))
