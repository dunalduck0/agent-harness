from __future__ import annotations

import json
import os
import subprocess
import sys
import threading
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pytest
from scripts.helpers.runtime import (
    Run,
    cleanup_runs,
    filter_logs,
    write_log,
)

import utils.run_state as runtime


def test_helpers_share_application_run_state() -> None:
    assert Run is runtime.Run
    assert write_log is runtime.write_log
    assert cleanup_runs is runtime.cleanup_runs
    assert filter_logs is runtime.filter_logs


def test_run_directories_are_unique(tmp_path: Path) -> None:
    barrier = threading.Barrier(2)

    def run() -> str:
        with Run(tmp_path) as directory:
            (directory / "fixture").write_text("fixture", encoding="utf-8")
            barrier.wait(timeout=10)
            assert (directory / "fixture").is_file()
            return directory.name

    with ThreadPoolExecutor(max_workers=2) as pool:
        names = list(pool.map(lambda _: run(), range(2)))
    assert len(set(names)) == 2
    assert {directory.name for directory in (tmp_path / "runs").iterdir()} == set(names)
    assert cleanup_runs(tmp_path) == 2
    assert list((tmp_path / "runs").iterdir()) == []


def test_cleanup_refuses_unmarked_or_linked(tmp_path: Path) -> None:
    runs = tmp_path / "runs"
    runs.mkdir()
    foreign = runs / "foreign"
    foreign.mkdir()
    with Run(tmp_path) as active:
        with pytest.raises(ValueError):
            cleanup_runs(tmp_path)
        assert active.is_dir()
        assert foreign.is_dir()
        foreign.rmdir()
        with pytest.raises(ValueError):
            cleanup_runs(tmp_path)
        assert active.is_dir()
    assert cleanup_runs(tmp_path) == 1
    target = tmp_path / "outside"
    target.mkdir()
    link = runs / "link"
    try:
        link.symlink_to(target, target_is_directory=True)
    except OSError:
        if os.name != "nt":
            pytest.skip("Directory symlinks are unavailable")
        result = subprocess.run(
            ["cmd", "/c", "mklink", "/J", str(link), str(target)],
            capture_output=True,
            check=False,
        )
        if result.returncode:
            pytest.skip("Directory links are unavailable")
    with pytest.raises(ValueError):
        cleanup_runs(tmp_path)
    assert target.is_dir()


def test_log_omits_sensitive_content(tmp_path: Path) -> None:
    with Run(tmp_path) as directory:
        write_log(directory, "info", "run", "started", 0)
        event = json.loads((directory / "events.jsonl").read_text(encoding="utf-8"))
        assert set(event) == {
            "requestId",
            "timestamp",
            "level",
            "stage",
            "outcome",
            "durationMs",
        }
        with pytest.raises(ValueError):
            write_log(directory, "info", "sensitive prompt", "started", 0)


def test_log_filters(tmp_path: Path) -> None:
    with Run(tmp_path) as directory:
        write_log(directory, "info", "run", "started", 0)
        write_log(directory, "error", "run", "failed", 1)
        events = list(filter_logs(tmp_path, level="error", request_id=directory.name))
        assert len(events) == 1
        assert events[0]["outcome"] == "failed"
        assert list(filter_logs(tmp_path, text="started"))[0]["level"] == "info"
        assert list(filter_logs(tmp_path, since="9999-01-01T00:00:00+00:00")) == []


def test_cleanup_refuses_another_process(tmp_path: Path) -> None:
    code = (
        "import sys; from pathlib import Path; "
        "from scripts.helpers.runtime import Run; "
        "run = Run(Path(sys.argv[1])); directory = run.__enter__(); "
        "print(directory, flush=True); sys.stdin.read(1); run.__exit__()"
    )
    process = subprocess.Popen(
        [sys.executable, "-c", code, str(tmp_path)],
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        text=True,
        cwd=Path(__file__).resolve().parents[2],
    )
    try:
        assert process.stdout is not None
        line = process.stdout.readline().strip()
        assert line
        directory = Path(line)
        assert directory.parent == tmp_path / "runs"
        assert directory.is_dir()
        with Run(tmp_path) as other:
            with pytest.raises(ValueError):
                cleanup_runs(tmp_path)
            assert directory.is_dir() and other.is_dir()
        assert process.stdin is not None
        process.stdin.write("x")
        process.stdin.flush()
        assert process.wait(timeout=10) == 0
        assert cleanup_runs(tmp_path) == 2
    finally:
        if process.poll() is None:
            process.kill()
            process.wait()
        if process.stdin:
            process.stdin.close()
        if process.stdout:
            process.stdout.close()


def test_log_rejects_unexpected_fields(tmp_path: Path) -> None:
    with Run(tmp_path) as directory:
        write_log(directory, "info", "run", "started", 0)
        path = directory / "events.jsonl"
        event = json.loads(path.read_text(encoding="utf-8"))
        event["message"] = "not metadata"
        path.write_text(json.dumps(event) + "\n", encoding="utf-8")
        with pytest.raises(ValueError):
            list(filter_logs(tmp_path))


def test_cleanup_refuses_junction(tmp_path: Path) -> None:
    if os.name != "nt":
        pytest.skip("Windows junctions are unavailable")
    runs = tmp_path / "runs"
    runs.mkdir()
    target = tmp_path / "target"
    target.mkdir()
    (target / "sentinel").write_text("intact", encoding="utf-8")
    result = subprocess.run(
        ["cmd", "/c", "mklink", "/J", str(runs / "junction"), str(target)],
        capture_output=True,
        check=False,
    )
    if result.returncode:
        pytest.skip("Windows junction creation is unavailable")
    with pytest.raises(ValueError):
        cleanup_runs(tmp_path)
    assert (target / "sentinel").read_text(encoding="utf-8") == "intact"


def test_marker_replacement_retries_sharing_violation(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    with Run(tmp_path) as directory:
        original = os.replace
        attempts = 0

        def replace(source: object, target: object) -> None:
            nonlocal attempts
            attempts += 1
            if attempts == 1:
                raise PermissionError("sharing violation")
            original(source, target)

        with monkeypatch.context() as patch:
            patch.setattr(runtime.os, "replace", replace)
            runtime._write_marker(directory, directory.name, os.getpid())
        assert attempts == 2


def test_marker_read_retries_sharing_violation(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    with Run(tmp_path) as directory:
        original = Path.read_text
        attempts = 0

        def read_text(path: Path, *args: object, **kwargs: object) -> str:
            nonlocal attempts
            attempts += 1
            if attempts == 1:
                raise PermissionError("sharing violation")
            return original(path, encoding="utf-8")

        with monkeypatch.context() as patch:
            patch.setattr(Path, "read_text", read_text)
            assert runtime._inspect(directory) == os.getpid()
        assert attempts == 2
