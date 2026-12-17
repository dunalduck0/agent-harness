import os
import stat
import subprocess
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest

from providers.configure_groq import configure
from providers.credentials import load_key, protect, unprotect
from utils.errors import AgentError


def test_configure_key_is_encrypted(tmp_path: Path) -> None:
    directory = tmp_path / "Groq"
    path = directory / "api-key.txt"
    configure(path, False, lambda _: "synthetic-only")
    assert "synthetic-only" not in path.read_text(encoding="ascii")


def test_saved_key_works_in_new_process(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    directory = tmp_path / "Groq"
    path = directory / "api-key.txt"
    configure(path, False, lambda _: "synthetic-only")
    monkeypatch.setenv("LOCALAPPDATA", str(tmp_path))
    monkeypatch.delenv("GROQ_API_KEY", raising=False)
    assert load_key() == "synthetic-only"
    result = subprocess.run(
        [
            sys.executable,
            "-c",
            "from providers.credentials import load_key; "
            "print(load_key() == 'synthetic-only')",
        ],
        capture_output=True,
        text=True,
        check=True,
        env=dict(os.environ),
    )
    assert result.stdout.strip() == "True"


def test_powershell_python_dpapi_interoperability() -> None:
    key = "synthetic-only"
    encrypted = protect(key.encode("utf-16-le")).hex()
    ps = (
        "$value = [Console]::In.ReadLine() | ConvertTo-SecureString; "
        "$plain = [System.Net.NetworkCredential]::new('', $value).Password; "
        "if ($plain -ne 'synthetic-only') { exit 1 }; "
        "ConvertTo-SecureString 'synthetic-only' -AsPlainText -Force | "
        "ConvertFrom-SecureString"
    )
    result = subprocess.run(
        ["pwsh", "-NoProfile", "-Command", ps],
        input=encrypted,
        capture_output=True,
        text=True,
        check=True,
    )
    assert unprotect(bytes.fromhex(result.stdout.strip())).decode("utf-16-le") == key


def test_configure_no_overwrite(tmp_path: Path) -> None:
    path = tmp_path / "key"
    configure(path, False, lambda _: "first")
    original = path.read_bytes()
    with pytest.raises(AgentError, match="already configured"):
        configure(path, False, lambda _: pytest.fail("unexpected prompt"))
    assert path.read_bytes() == original


def test_configure_explicit_replace(tmp_path: Path) -> None:
    path = tmp_path / "key"
    configure(path, False, lambda _: "first")
    configure(path, True, lambda _: "second")
    assert unprotect(bytes.fromhex(path.read_text())).decode("utf-16-le") == "second"


def test_configure_failed_replace_preserves_key(tmp_path: Path) -> None:
    path = tmp_path / "key"
    configure(path, False, lambda _: "first")
    original = path.read_bytes()

    def fail(_: bytes) -> bytes:
        raise OSError("failure")

    with pytest.raises(OSError):
        configure(path, True, lambda _: "second", fail)
    assert path.read_bytes() == original


def test_configure_write_failure_preserves_key(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    path = tmp_path / "key"
    configure(path, False, lambda _: "first")
    original = path.read_bytes()

    def fail(*args: object) -> None:
        raise OSError("failure")

    monkeypatch.setattr(os, "replace", fail)
    with pytest.raises(OSError):
        configure(path, True, lambda _: "second")
    assert path.read_bytes() == original
    assert list(tmp_path.iterdir()) == [path]
    with pytest.raises(AgentError):
        configure(path, True, lambda _: "")
    assert path.read_bytes() == original


def test_configure_rejects_empty_and_noninteractive(tmp_path: Path) -> None:
    path = tmp_path / "key"
    with pytest.raises(AgentError):
        configure(path, True, lambda _: "")
    assert not path.exists()
    result = subprocess.run(
        [sys.executable, "-m", "providers.configure_groq"],
        input="",
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode == 1
    assert "Setup requires an interactive terminal." in result.stderr


def test_configure_rejects_reparse_path(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    target = tmp_path / "target"
    target.write_text("unchanged")
    original_lstat = Path.lstat

    def fake_lstat(path: Path) -> object:
        if path == target:
            return SimpleNamespace(st_mode=stat.S_IFREG, st_file_attributes=0x400)
        return original_lstat(path)

    monkeypatch.setattr(Path, "lstat", fake_lstat)
    with pytest.raises(OSError):
        configure(target, True, lambda _: "synthetic")
    assert target.read_text() == "unchanged"


def test_environment_key_precedence(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("LOCALAPPDATA", str(tmp_path))
    monkeypatch.setenv("GROQ_API_KEY", "environment-synthetic")
    assert load_key() == "environment-synthetic"


def test_empty_environment_key_no_fallback(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("LOCALAPPDATA", str(tmp_path))
    monkeypatch.setenv("GROQ_API_KEY", "")
    with pytest.raises(AgentError, match="ProviderUnavailable"):
        load_key()


@pytest.mark.parametrize("data", ["not hex", "001122"])
def test_unreadable_key_no_post(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, data: str
) -> None:
    directory = tmp_path / "Groq"
    directory.mkdir()
    (directory / "api-key.txt").write_text(data)
    monkeypatch.setenv("LOCALAPPDATA", str(tmp_path))
    monkeypatch.delenv("GROQ_API_KEY", raising=False)
    with pytest.raises(AgentError, match="ProviderUnavailable"):
        load_key()
