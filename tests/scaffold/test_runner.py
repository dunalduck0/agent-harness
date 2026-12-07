import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
RUNNER = ROOT / "scripts" / "run.ps1"
SETUP = ROOT / "setup.ps1"
COMPARE = ROOT / "compare.ps1"


def fake_uv(
    tmp_path: Path, exit_code: int = 0, version: str = "uv 0.6.8"
) -> tuple[dict[str, str], Path]:
    args_file = tmp_path / "uv-args.txt"
    uv = tmp_path / "uv.cmd"
    uv.write_text(
        "@echo off\r\n"
        'if "%~1"=="--version" (\r\n'
        f"  echo {version}\r\n"
        "  exit /b 0\r\n"
        ")\r\n"
        '> "%RUNNER_ARGS_FILE%" echo %*\r\n'
        "exit /b %RUNNER_EXIT_CODE%\r\n",
        encoding="utf-8",
    )
    env = os.environ.copy()
    env["PATH"] = f"{tmp_path};{env['PATH']}"
    env["RUNNER_ARGS_FILE"] = str(args_file)
    env["RUNNER_EXIT_CODE"] = str(exit_code)
    return env, args_file


@pytest.mark.skipif(shutil.which("pwsh") is None, reason="PowerShell is required")
def test_runner_translates_dev_arguments(tmp_path: Path) -> None:
    env, args_file = fake_uv(tmp_path)
    result = subprocess.run(
        [
            "pwsh",
            "-NoProfile",
            "-File",
            str(RUNNER),
            "dev",
            "-Message",
            "hello world",
            "-Provider",
            "Fake",
        ],
        cwd=ROOT,
        env=env,
        capture_output=True,
        text=True,
        check=False,
    )

    assert result.returncode == 0, result.stderr
    arguments = args_file.read_text(encoding="utf-8")
    assert "run --locked --no-sync --offline python scripts/run.py dev" in arguments
    assert "--message" in arguments
    assert '"hello world"' in arguments
    assert "--provider Fake" in arguments


@pytest.mark.skipif(shutil.which("pwsh") is None, reason="PowerShell is required")
def test_runner_translates_health_provider(tmp_path: Path) -> None:
    env, args_file = fake_uv(tmp_path)
    result = subprocess.run(
        [
            "pwsh",
            "-NoProfile",
            "-File",
            str(RUNNER),
            "health",
            "-Provider",
            "Fake",
        ],
        cwd=ROOT,
        env=env,
        capture_output=True,
        text=True,
        check=False,
    )

    assert result.returncode == 0, result.stderr
    arguments = args_file.read_text(encoding="utf-8")
    assert "python scripts/run.py health --provider Fake" in arguments


@pytest.mark.skipif(shutil.which("pwsh") is None, reason="PowerShell is required")
def test_runner_translates_logs_filters(tmp_path: Path) -> None:
    env, args_file = fake_uv(tmp_path)
    result = subprocess.run(
        [
            "pwsh",
            "-NoProfile",
            "-File",
            str(RUNNER),
            "logs",
            "-Since",
            "2026-12-05T10:00:00+01:00",
            "-Level",
            "warning",
            "-RequestId",
            "request-123",
            "-Text",
            "search phrase",
        ],
        cwd=ROOT,
        env=env,
        capture_output=True,
        text=True,
        check=False,
    )

    assert result.returncode == 0, result.stderr
    arguments = args_file.read_text(encoding="utf-8")
    assert (
        "python scripts/run.py logs --since 2026-12-05T10:00:00+01:00 "
        "--level warning --request-id request-123 --text "
        '"search phrase"'
    ) in arguments


@pytest.mark.skipif(shutil.which("pwsh") is None, reason="PowerShell is required")
def test_runner_propagates_uv_exit_code(tmp_path: Path) -> None:
    env, _ = fake_uv(tmp_path, exit_code=17)
    result = subprocess.run(
        ["pwsh", "-NoProfile", "-File", str(RUNNER), "setup"],
        cwd=ROOT,
        env=env,
        capture_output=True,
        text=True,
        check=False,
    )

    assert result.returncode == 17


@pytest.mark.skipif(shutil.which("pwsh") is None, reason="PowerShell is required")
def test_setup_uses_approved_index_for_locked_dependencies(tmp_path: Path) -> None:
    env, args_file = fake_uv(tmp_path)
    result = subprocess.run(
        ["pwsh", "-NoProfile", "-File", str(RUNNER), "setup"],
        cwd=ROOT,
        env=env,
        capture_output=True,
        text=True,
        check=False,
    )

    assert result.returncode == 0, result.stderr
    arguments = args_file.read_text(encoding="utf-8")
    assert (
        "sync --locked --all-groups --no-python-downloads --default-index "
        "https://packagefeedproxy.microsoft.io/pypi/simple"
    ) in arguments


@pytest.mark.skipif(shutil.which("pwsh") is None, reason="PowerShell is required")
def test_runner_rejects_unpinned_uv_version(tmp_path: Path) -> None:
    env, args_file = fake_uv(tmp_path, version="uv 0.7.0")
    result = subprocess.run(
        ["pwsh", "-NoProfile", "-File", str(RUNNER), "setup"],
        cwd=ROOT,
        env=env,
        capture_output=True,
        text=True,
        check=False,
    )

    assert result.returncode != 0
    assert "uv 0.6.8 is required" in result.stderr
    assert not args_file.exists()


@pytest.mark.skipif(shutil.which("pwsh") is None, reason="PowerShell is required")
def test_runner_rejects_dev_arguments_for_other_targets(tmp_path: Path) -> None:
    env, args_file = fake_uv(tmp_path)
    result = subprocess.run(
        ["pwsh", "-NoProfile", "-File", str(RUNNER), "check", "-Message", "unused"],
        cwd=ROOT,
        env=env,
        capture_output=True,
        text=True,
        check=False,
    )

    assert result.returncode == 2
    assert "-Message is only valid for the dev target." in result.stderr
    assert not args_file.exists()


@pytest.mark.skipif(shutil.which("pwsh") is None, reason="PowerShell is required")
def test_runner_rejects_logs_filters_for_other_targets(tmp_path: Path) -> None:
    env, args_file = fake_uv(tmp_path)
    result = subprocess.run(
        ["pwsh", "-NoProfile", "-File", str(RUNNER), "check", "-Level", "error"],
        cwd=ROOT,
        env=env,
        capture_output=True,
        text=True,
        check=False,
    )

    assert result.returncode == 2
    assert "only valid for the logs target." in result.stderr
    assert not args_file.exists()


@pytest.mark.skipif(shutil.which("pwsh") is None, reason="PowerShell is required")
def test_setup_translates_replace_switch(tmp_path: Path) -> None:
    env, args_file = fake_uv(tmp_path)
    result = subprocess.run(
        ["pwsh", "-NoProfile", "-File", str(SETUP), "-Replace"],
        cwd=ROOT,
        env=env,
        capture_output=True,
        text=True,
        check=False,
    )

    assert result.returncode == 0, result.stderr
    arguments = args_file.read_text(encoding="utf-8")
    assert (
        "run --locked --no-sync --offline python -m providers.configure_groq"
        in arguments
    )
    assert "--replace" in arguments


@pytest.mark.skipif(shutil.which("pwsh") is None, reason="PowerShell is required")
def test_compare_translates_repeat_count(tmp_path: Path) -> None:
    env, args_file = fake_uv(tmp_path)
    result = subprocess.run(
        ["pwsh", "-NoProfile", "-File", str(COMPARE), "-Repeats", "3"],
        cwd=ROOT,
        env=env,
        capture_output=True,
        text=True,
        check=False,
    )

    assert result.returncode == 0, result.stderr
    arguments = args_file.read_text(encoding="utf-8")
    assert (
        "run --locked --no-sync --offline python scripts/benchmark/compare.py"
        in arguments
    )
    assert "--repeats 3" in arguments


def test_unknown_target_fails_clearly() -> None:
    result = subprocess.run(
        [
            "pwsh",
            "-NoProfile",
            "-File",
            str(RUNNER),
            "not-a-target",
        ],
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=False,
    )

    assert result.returncode != 0
    assert "Unknown target" in result.stderr


def test_unavailable_helper_fails_clearly(tmp_path: Path) -> None:
    result = subprocess.run(
        [
            sys.executable,
            "-c",
            (
                "import sys; from pathlib import Path; from scripts import run; "
                "run.ROOT = Path(sys.argv[1]); raise SystemExit(run.main(['dev']))"
            ),
            str(tmp_path),
        ],
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=False,
    )

    assert result.returncode != 0
    assert "not available yet" in result.stderr
