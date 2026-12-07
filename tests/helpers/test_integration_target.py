from __future__ import annotations

import subprocess
from pathlib import Path

import pytest
from scripts.helpers import test_integration


def test_missing_integration_directory_fails(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    assert test_integration.main(tmp_path) == 2
    assert "Integration tests are not available" in capsys.readouterr().err


def test_integration_target_invokes_pytest_and_propagates_exit(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    (tmp_path / "tests" / "integration").mkdir(parents=True)
    calls: list[list[str]] = []

    def run(args: list[str], *, cwd: Path, check: bool) -> subprocess.CompletedProcess:
        assert cwd == tmp_path
        assert not check
        calls.append(args)
        return subprocess.CompletedProcess(args, 5)

    monkeypatch.setattr(test_integration.subprocess, "run", run)
    assert test_integration.main(tmp_path) == 5
    assert calls[0][-2:] == ["pytest", "tests/integration"]


def test_empty_integration_directory_is_not_success(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    (tmp_path / "tests" / "integration").mkdir(parents=True)
    assert test_integration.main(tmp_path) == 5
    assert "No integration tests were collected" in capsys.readouterr().err


def test_integration_target_executes_a_test(tmp_path: Path) -> None:
    directory = tmp_path / "tests" / "integration"
    directory.mkdir(parents=True)
    (directory / "test_synthetic.py").write_text(
        "def test_synthetic():\n    assert True\n", encoding="utf-8"
    )
    assert test_integration.main(tmp_path) == 0
