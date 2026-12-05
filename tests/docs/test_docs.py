"""Documentation gate regression tests."""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
CHECKER = ROOT / "scripts" / "checks" / "docs.py"
DATE = "2026-12-05"


@pytest.fixture
def knowledge_base(tmp_path: Path) -> Path:
    def write(name: str, text: str) -> None:
        path = tmp_path / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")

    metadata = f"Owner: @owner\nLast verified: {DATE}\n"
    write("AGENTS.md", "# Agents\n")
    write(
        "ARCHITECTURE.md",
        f"# Architecture\n{metadata}\n"
        "| Domain | Path | Responsibility | Public interface |\n"
        "|---|---|---|---|\n| Agent | `src/agent/` | Agent | agent |\n",
    )
    write(
        "docs/QUALITY_SCORE.md",
        f"# Quality\n{metadata}\n| Domain | Tests |\n|---|---|\n| agent | - |\n",
    )
    write("docs/design-docs/index.md", "[Core](core.md)\n")
    write("docs/design-docs/core.md", "# Core\n")
    write("docs/product-specs/index.md", "# Specs\n")
    write("docs/references/index.md", "# References\n")
    write("docs/generated/index.md", "[API](api.md)\n")
    write("docs/generated/api.md", "generated\n")
    write(
        "scripts/checks/docs_generate.py",
        "def generate():\n    return 'generated\\n'\n",
    )
    return tmp_path


def check(root: Path) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, str(CHECKER), str(root), "--today", DATE],
        capture_output=True,
        text=True,
        check=False,
    )


def test_valid_fixture_passes(knowledge_base: Path) -> None:
    result = check(knowledge_base)
    assert result.returncode == 0, result.stderr


@pytest.mark.parametrize(
    ("name", "content", "rule"),
    [
        ("docs/design-docs/core.md", "[broken](missing.md)\n", "link"),
        ("docs/design-docs/index.md", "# Design\n", "index"),
        (
            "docs/QUALITY_SCORE.md",
            "Owner: @owner\nLast verified: 2020-01-01\n"
            "| Domain | Tests |\n|---|---|\n| agent | - |\n",
            "date",
        ),
        ("docs/generated/api.md", "manually changed\n", "generated"),
    ],
)
def test_invalid_fixture_reports_rule_fix_and_doc(
    knowledge_base: Path, name: str, content: str, rule: str
) -> None:
    (knowledge_base / name).write_text(content, encoding="utf-8")
    result = check(knowledge_base)
    assert result.returncode != 0
    assert rule in result.stderr.lower()
    assert "fix" in result.stderr.lower()
    assert "see " in result.stderr.lower()


def test_link_anchor_is_checked(knowledge_base: Path) -> None:
    (knowledge_base / "docs/design-docs/index.md").write_text(
        "[Core](core.md#missing)\n", encoding="utf-8"
    )
    result = check(knowledge_base)
    assert result.returncode != 0
    assert "anchor" in result.stderr


def test_planned_path_only_allowed_until_owner_task_done(knowledge_base: Path) -> None:
    plan = knowledge_base / "docs/exec-plans/active/plan.md"
    plan.parent.mkdir(parents=True)
    sections = [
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
    ]
    text = "\n".join(f"## {section}\n" for section in sections)
    text += "\n### T-07: Future\n- **Owns:** `future/`\n"
    plan.write_text(text, encoding="utf-8")
    (knowledge_base / "AGENTS.md").write_text(
        "[Future](future/thing.md)\n", encoding="utf-8"
    )
    assert check(knowledge_base).returncode == 0
    plan.write_text(text + "\n- 2026-12-05 T-07 DONE\n", encoding="utf-8")
    result = check(knowledge_base)
    assert result.returncode != 0
    assert "broken link" in result.stderr


def test_missing_plan_section_fails(knowledge_base: Path) -> None:
    plan = knowledge_base / "docs/exec-plans/active/plan.md"
    plan.parent.mkdir(parents=True)
    plan.write_text("# Plan\n", encoding="utf-8")
    result = check(knowledge_base)
    assert result.returncode != 0
    assert "missing plan section" in result.stderr


def test_domain_mismatch_fails(knowledge_base: Path) -> None:
    quality = knowledge_base / "docs/QUALITY_SCORE.md"
    quality.write_text(
        f"Owner: @owner\nLast verified: {DATE}\n"
        "| Domain | Tests |\n|---|---|\n| other | - |\n",
        encoding="utf-8",
    )
    result = check(knowledge_base)
    assert result.returncode != 0
    assert "domain consistency" in result.stderr


def test_agents_line_limit(knowledge_base: Path) -> None:
    agents = knowledge_base / "AGENTS.md"
    agents.write_text("line\n" * 120, encoding="utf-8")
    assert check(knowledge_base).returncode == 0
    agents.write_text("line\n" * 121, encoding="utf-8")
    assert "120 lines" in check(knowledge_base).stderr


@pytest.mark.parametrize(
    ("verified", "passes"),
    [
        ("2026-09-06", True),
        ("2026-09-05", False),
        ("2026-12-06", False),
        ("not-a-date", False),
    ],
)
def test_date_boundaries(knowledge_base: Path, verified: str, passes: bool) -> None:
    quality = knowledge_base / "docs/QUALITY_SCORE.md"
    text = quality.read_text(encoding="utf-8").replace(DATE, verified)
    quality.write_text(text, encoding="utf-8")
    assert (check(knowledge_base).returncode == 0) is passes


def test_missing_owner_fails(knowledge_base: Path) -> None:
    path = knowledge_base / "ARCHITECTURE.md"
    path.write_text(
        path.read_text(encoding="utf-8").replace("Owner: @owner\n", ""),
        encoding="utf-8",
    )
    assert "missing owner" in check(knowledge_base).stderr


def test_reference_links_checked_and_counted_in_indexes(knowledge_base: Path) -> None:
    index = knowledge_base / "docs/design-docs/index.md"
    index.write_text("[Core][guide]\n\n[guide]: core.md\n", encoding="utf-8")
    assert check(knowledge_base).returncode == 0
    index.write_text("[Core][guide]\n\n[guide]: missing.md\n", encoding="utf-8")
    result = check(knowledge_base)
    assert "broken link" in result.stderr
    assert "missing index entry" in result.stderr


def test_nested_documents_require_reachable_indexes(knowledge_base: Path) -> None:
    folder = knowledge_base / "docs/design-docs/nested"
    folder.mkdir()
    (folder / "page.md").write_text("# Page\n", encoding="utf-8")
    assert "missing index entry" in check(knowledge_base).stderr
    (folder / "index.md").write_text("[Page](page.md)\n", encoding="utf-8")
    assert "missing index entry" in check(knowledge_base).stderr
    index = knowledge_base / "docs/design-docs/index.md"
    index.write_text("[Core](core.md)\n[Nested](nested/index.md)\n", encoding="utf-8")
    assert check(knowledge_base).returncode == 0


@pytest.mark.parametrize(
    "link", ["[Spaced](<spaced name.md>)", "[Spaced][s]\n\n[s]: <spaced name.md>"]
)
def test_angle_bracket_destinations_with_spaces(
    knowledge_base: Path, link: str
) -> None:
    directory = knowledge_base / "docs/design-docs"
    (directory / "spaced name.md").write_text("# Spaced\n", encoding="utf-8")
    (directory / "index.md").write_text(f"[Core](core.md)\n{link}\n", encoding="utf-8")
    assert check(knowledge_base).returncode == 0


def test_link_destination_with_nested_parentheses(knowledge_base: Path) -> None:
    directory = knowledge_base / "docs/design-docs"
    (directory / "nested(one(two)).md").write_text("# Nested\n", encoding="utf-8")
    (directory / "index.md").write_text(
        "[Core](core.md)\n[Nested](nested(one(two)).md)\n", encoding="utf-8"
    )
    assert check(knowledge_base).returncode == 0
