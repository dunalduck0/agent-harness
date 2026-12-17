from __future__ import annotations

import subprocess
import sys
from pathlib import Path

from scripts.gates import test as test_gate


def test_missing_test_group_fails(tmp_path: Path, capsys) -> None:
    assert test_gate.collect_group(tmp_path, "tests/unit") == 2
    assert "Required test group is missing: tests/unit." in capsys.readouterr().err


def test_empty_test_group_fails_collection(tmp_path: Path, monkeypatch, capsys) -> None:
    (tmp_path / "tests" / "unit").mkdir(parents=True)

    def collect(
        arguments: list[str],
        *,
        cwd: Path,
        capture_output: bool,
        text: bool,
        check: bool,
    ) -> subprocess.CompletedProcess[str]:
        assert arguments == [
            sys.executable,
            "-m",
            "pytest",
            "--collect-only",
            "-q",
            "tests/unit",
        ]
        assert cwd == tmp_path
        assert capture_output and text and not check
        return subprocess.CompletedProcess(arguments, 5, stdout="no tests collected")

    monkeypatch.setattr(test_gate.subprocess, "run", collect)

    assert test_gate.collect_group(tmp_path, "tests/unit") == 2
    assert "No tests were collected from required group tests/unit." in (
        capsys.readouterr().err
    )
