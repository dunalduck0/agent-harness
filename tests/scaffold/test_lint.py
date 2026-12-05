import subprocess
import sys
from pathlib import Path

from scripts.gates import lint
from scripts.targets import check

ROOT = Path(__file__).resolve().parents[2]


def test_lint_runs_ruff_and_taste_once(monkeypatch) -> None:
    calls: list[tuple[list[str], Path, bool]] = []

    def fake_run(
        arguments: list[str], *, cwd: Path, check: bool
    ) -> subprocess.CompletedProcess[str]:
        calls.append((arguments, cwd, check))
        return subprocess.CompletedProcess(arguments, 0)

    monkeypatch.setattr(lint.subprocess, "run", fake_run)

    assert lint.main() == 0
    assert calls == [
        ([sys.executable, "-m", "ruff", "check", "."], ROOT, False),
        ([sys.executable, str(lint.TASTE_CHECKER)], ROOT, False),
    ]


def test_lint_fails_clearly_when_taste_checker_is_missing(
    monkeypatch, tmp_path: Path, capsys
) -> None:
    calls: list[list[str]] = []

    def fake_run(
        arguments: list[str], *, cwd: Path, check: bool
    ) -> subprocess.CompletedProcess[str]:
        calls.append(arguments)
        return subprocess.CompletedProcess(arguments, 0)

    monkeypatch.setattr(lint, "TASTE_CHECKER", tmp_path / "missing.py")
    monkeypatch.setattr(lint.subprocess, "run", fake_run)

    assert lint.main() == 2
    assert "Custom taste checker is missing" in capsys.readouterr().err
    assert calls == []


def test_check_runs_taste_through_lint_only(monkeypatch) -> None:
    calls: list[Path] = []

    def fake_run(
        arguments: list[str], *, cwd: Path, check: bool
    ) -> subprocess.CompletedProcess[str]:
        calls.append(Path(arguments[1]))
        return subprocess.CompletedProcess(arguments, 0)

    monkeypatch.setattr(check.subprocess, "run", fake_run)

    assert check.main() == 0
    assert calls.count(ROOT / "scripts" / "gates" / "lint.py") == 1
    assert ROOT / "scripts" / "gates" / "taste.py" not in calls
