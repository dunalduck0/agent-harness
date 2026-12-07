import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
FIXTURES = Path(__file__).parent / "fixtures"


def run_check(name: str, root: Path) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, str(ROOT / "scripts" / "checks" / f"{name}.py"), str(root)],
        capture_output=True,
        text=True,
        check=False,
    )


def fixture(root: Path, name: str, target: str) -> None:
    path = root / target
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text((FIXTURES / name).read_text(encoding="utf-8"), encoding="utf-8")


def test_illegal_edge_reports_rule_fix_and_documentation(tmp_path: Path) -> None:
    fixture(tmp_path, "illegal_edge.py.fixture", "src/agent/service/example.py")
    result = run_check("architecture", tmp_path)
    assert result.returncode != 0
    assert all(term in result.stderr for term in ("import", "fix", "ARCHITECTURE.md"))


def test_untracked_todo_reports_rule_fix_and_documentation(tmp_path: Path) -> None:
    fixture(tmp_path, "untracked_todo.py.fixture", "src/example.py")
    result = run_check("taste", tmp_path)
    assert result.returncode != 0
    assert all(term in result.stderr for term in ("TODO", "fix", "core-beliefs.md"))


@pytest.mark.parametrize("debt_id", ["TD-1", "TD-1234"])
def test_todo_with_malformed_debt_id_fails(tmp_path: Path, debt_id: str) -> None:
    path = tmp_path / "src" / "example.py"
    path.parent.mkdir(parents=True)
    path.write_text(f"# TODO({debt_id}): follow up\n", encoding="utf-8")
    assert run_check("taste", tmp_path).returncode != 0


def test_valid_fixture_passes(tmp_path: Path) -> None:
    fixture(tmp_path, "valid.py.fixture", "src/agent/service/example.py")
    assert run_check("architecture", tmp_path).returncode == 0
    assert run_check("taste", tmp_path).returncode == 0


@pytest.mark.parametrize(
    ("source", "imported"),
    [
        ("agent/types/example.py", "import agent.service"),
        ("agent/service/example.py", "from ..runtime import entry"),
        ("agent/config/example.py", "from agent import service"),
        ("providers/example.py", "import agent.types"),
        ("utils/example.py", "from providers import client"),
        ("agent/runtime/example.py", "import app"),
        ("app/example.py", "import agent.service"),
        ("agent/types/example.py", "from ... import service"),
    ],
)
def test_forbidden_import_forms(tmp_path: Path, source: str, imported: str) -> None:
    path = tmp_path / "src" / source
    path.parent.mkdir(parents=True)
    path.write_text(imported + "\n", encoding="utf-8")
    assert run_check("architecture", tmp_path).returncode != 0


@pytest.mark.parametrize(
    ("source", "imported"),
    [
        ("agent/service/example.py", "from agent.types import message"),
        ("agent/runtime/example.py", "from ..service import invoke"),
        ("agent/service/example.py", "import providers"),
        ("providers/example.py", "from utils import helpers"),
        ("app/example.py", "from agent.runtime import entry"),
        ("agent/types/example.py", "import json"),
    ],
)
def test_allowed_import_forms(tmp_path: Path, source: str, imported: str) -> None:
    path = tmp_path / "src" / source
    path.parent.mkdir(parents=True)
    path.write_text(imported + "\n", encoding="utf-8")
    assert run_check("architecture", tmp_path).returncode == 0


@pytest.mark.parametrize("name", ["api_key", "secret_key", "token", "access_token"])
def test_literal_secret_fails_without_exposing_value(tmp_path: Path, name: str) -> None:
    path = tmp_path / "src" / "config.py"
    path.parent.mkdir(parents=True)
    secret = "dummy" + "-credential-value"
    path.write_text(f'{name} = "{secret}"\n', encoding="utf-8")
    result = run_check("taste", tmp_path)
    assert result.returncode != 0
    assert all(term in result.stderr for term in ("secret", "fix", "SECURITY.md"))
    assert secret not in result.stderr
