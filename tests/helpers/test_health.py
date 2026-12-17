from __future__ import annotations

import importlib
import socket
import subprocess
from pathlib import Path

import pytest

from providers import credentials
from utils.errors import AgentError


@pytest.fixture
def health(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> object:
    helper_dir = Path(__file__).resolve().parents[2] / "scripts" / "helpers"
    monkeypatch.syspath_prepend(str(helper_dir))
    module = importlib.import_module("scripts.helpers.health")
    monkeypatch.setattr(module.shutil, "which", lambda _: str(tmp_path / "pwsh.exe"))

    def deny_network(*args: object, **kwargs: object) -> None:
        raise AssertionError("Health must not connect to a network")

    monkeypatch.setattr(socket.socket, "connect", deny_network)

    def run(*args: object, **kwargs: object) -> subprocess.CompletedProcess[str]:
        return subprocess.CompletedProcess([], 0, stdout="7.6.10\n")

    monkeypatch.setattr(module.subprocess, "run", run)
    return module


@pytest.mark.parametrize(
    ("version", "expected"),
    [
        ("7.6.10", 0),
        ("7.6.11", 0),
        ("7.6.9", 1),
        ("7.5.99", 1),
        ("7.7.0", 1),
        ("7.6.11-preview.1", 1),
    ],
)
def test_health_powershell_version(
    health: object, monkeypatch: pytest.MonkeyPatch, version: str, expected: int
) -> None:
    def run(*args: object, **kwargs: object) -> subprocess.CompletedProcess[str]:
        return subprocess.CompletedProcess([], 0, stdout=version)

    monkeypatch.setattr(health.subprocess, "run", run)
    monkeypatch.setattr("sys.argv", ["health", "--provider", "Fake"])
    assert health.main() == expected


def test_groq_health_uses_offline_credential_preflight(
    health: object, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    calls = []

    def load_key() -> str:
        calls.append(True)
        return "synthetic-only"

    monkeypatch.setattr(credentials, "load_key", load_key)
    monkeypatch.setattr("sys.argv", ["health", "--provider", "Groq"])
    assert health.main() == 0
    assert calls == [True]
    captured = capsys.readouterr()
    assert "synthetic-only" not in captured.out + captured.err


def test_groq_health_sanitizes_credential_failure(
    health: object, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    def load_key() -> str:
        raise AgentError("ProviderUnavailable", "synthetic-secret")

    monkeypatch.setattr(credentials, "load_key", load_key)
    monkeypatch.setattr("sys.argv", ["health", "--provider", "Groq"])
    assert health.main() != 0
    captured = capsys.readouterr()
    assert "synthetic-secret" not in captured.out + captured.err
    assert (
        captured.err.strip()
        == f"Agent.ProviderUnavailable: {credentials.SETUP_MESSAGE}"
    )


def test_groq_health_environment_precedence(
    health: object,
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    monkeypatch.setenv("GROQ_API_KEY", "synthetic-env")
    monkeypatch.setenv("LOCALAPPDATA", str(tmp_path))

    def forbidden_path() -> Path:
        raise AssertionError("Saved credentials must not be accessed")

    monkeypatch.setattr(credentials, "credential_path", forbidden_path)
    monkeypatch.setattr("sys.argv", ["health", "--provider", "Groq"])
    assert health.main() == 0
    captured = capsys.readouterr()
    assert "synthetic-env" not in captured.out + captured.err


@pytest.mark.parametrize("value", ["", "  "])
def test_groq_health_rejects_empty_environment_override(
    health: object, monkeypatch: pytest.MonkeyPatch, tmp_path: Path, value: str
) -> None:
    monkeypatch.setenv("GROQ_API_KEY", value)
    monkeypatch.setenv("LOCALAPPDATA", str(tmp_path))

    def forbidden_path() -> Path:
        raise AssertionError("Saved credentials must not be accessed")

    monkeypatch.setattr(credentials, "credential_path", forbidden_path)
    monkeypatch.setattr("sys.argv", ["health", "--provider", "Groq"])
    assert health.main() != 0


def test_groq_health_checks_synthetic_saved_key(
    health: object, monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    monkeypatch.delenv("GROQ_API_KEY", raising=False)
    monkeypatch.setenv("LOCALAPPDATA", str(tmp_path))
    directory = tmp_path / "Groq"
    directory.mkdir()
    (directory / "api-key.txt").write_text("0102", encoding="ascii")
    monkeypatch.setattr(
        credentials, "unprotect", lambda encrypted: "synthetic".encode("utf-16-le")
    )
    monkeypatch.setattr("sys.argv", ["health", "--provider", "Groq"])
    assert health.main() == 0


def test_groq_health_rejects_synthetic_undecryptable_key(
    health: object, monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    monkeypatch.delenv("GROQ_API_KEY", raising=False)
    monkeypatch.setenv("LOCALAPPDATA", str(tmp_path))
    directory = tmp_path / "Groq"
    directory.mkdir()
    (directory / "api-key.txt").write_text("0102", encoding="ascii")

    def fail(encrypted: bytes) -> bytes:
        raise OSError("synthetic decryption failure")

    monkeypatch.setattr(credentials, "unprotect", fail)
    monkeypatch.setattr("sys.argv", ["health", "--provider", "Groq"])
    assert health.main() != 0


def test_groq_health_rejects_missing_key(
    health: object, monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    monkeypatch.delenv("GROQ_API_KEY", raising=False)
    monkeypatch.setenv("LOCALAPPDATA", str(tmp_path))
    monkeypatch.setattr("sys.argv", ["health", "--provider", "Groq"])
    assert health.main() != 0
