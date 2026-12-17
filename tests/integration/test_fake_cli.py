import subprocess
import sys


def test_fake_cli_and_metacharacters_are_data() -> None:
    message = "hello; $(not a command)"
    result = subprocess.run(
        [sys.executable, "-m", "app.main", "--provider", "Fake", "--message", message],
        capture_output=True,
        text=True,
        check=True,
    )
    assert result.stdout.strip() == message
    assert result.stderr == ""


def test_copilot_fails_closed() -> None:
    result = subprocess.run(
        [
            sys.executable,
            "-m",
            "app.main",
            "--provider",
            "Copilot",
            "--message",
            "hello",
        ],
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode == 1
    assert result.stdout == ""
    assert "IsolationUnverified" in result.stderr


def test_empty_message_fails_without_provider() -> None:
    result = subprocess.run(
        [sys.executable, "-m", "app.main", "--provider", "Copilot", "--message", "  "],
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode == 2
    assert result.stderr.strip() == "Message must not be empty."
    assert result.stdout == ""
