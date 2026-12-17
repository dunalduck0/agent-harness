import subprocess
import sys
from pathlib import Path

from scripts import run


def test_dispatch_rejects_unknown_target(capsys) -> None:
    assert run.dispatch("unknown", []) == 2
    assert "Unknown target 'unknown'." in capsys.readouterr().err


def test_dispatch_reports_missing_helper(monkeypatch, tmp_path: Path, capsys) -> None:
    monkeypatch.setattr(run, "ROOT", tmp_path)
    assert run.dispatch("dev", []) == 2
    error = capsys.readouterr().err
    assert "Target 'dev' is not available yet" in error
    assert "main.py" in error


def test_dispatch_uses_argument_list_and_propagates_exit_code(monkeypatch) -> None:
    received: dict[str, object] = {}

    def fake_run(
        arguments: list[str], *, cwd: Path, check: bool
    ) -> subprocess.CompletedProcess[str]:
        received["arguments"] = arguments
        received["cwd"] = cwd
        received["check"] = check
        return subprocess.CompletedProcess(arguments, 19)

    monkeypatch.setattr(run.subprocess, "run", fake_run)

    assert run.dispatch("check", ["--sample", "hello world"]) == 19
    assert received == {
        "arguments": [
            sys.executable,
            str(run.ROOT / "scripts" / "targets" / "check.py"),
            "--sample",
            "hello world",
        ],
        "cwd": run.ROOT,
        "check": False,
    }
