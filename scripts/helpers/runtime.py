"""Owned local run directories and strictly limited metadata logs."""

from __future__ import annotations

import ctypes
import json
import math
import os
import shutil
import stat
import time
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Iterator, Literal, TypedDict

ROOT = Path(__file__).resolve().parents[2]
RUNTIME = ROOT / ".runtime"
MARKER = ".agent-harness-run"
LEVELS = {"info", "warning", "error"}
STAGES = {"run", "validation", "provider", "cleanup"}
OUTCOMES = {"started", "succeeded", "failed", "timeout"}


class Event(TypedDict):
    requestId: str
    timestamp: str
    level: str
    stage: str
    outcome: str
    durationMs: int | float


def _linked(path: Path) -> bool:
    info = path.lstat()
    return stat.S_ISLNK(info.st_mode) or bool(
        getattr(info, "st_file_attributes", 0) & 0x400
    )


def _require_plain(path: Path) -> None:
    if _linked(path):
        raise ValueError(f"Refusing linked path: {path}")


def _prepare(runtime: Path) -> Path:
    if runtime.exists() or runtime.is_symlink():
        _require_plain(runtime)
    else:
        runtime.mkdir(parents=True, exist_ok=True)
        _require_plain(runtime)
    runs = runtime / "runs"
    if runs.exists() or runs.is_symlink():
        _require_plain(runs)
    else:
        runs.mkdir(exist_ok=True)
        _require_plain(runs)
    return runs


def _alive(pid: int) -> bool:
    if os.name == "nt":
        kernel = ctypes.WinDLL("kernel32", use_last_error=True)
        kernel.OpenProcess.argtypes = [ctypes.c_ulong, ctypes.c_int, ctypes.c_ulong]
        kernel.OpenProcess.restype = ctypes.c_void_p
        kernel.CloseHandle.argtypes = [ctypes.c_void_p]
        handle = kernel.OpenProcess(0x1000, False, pid)
        if handle:
            kernel.CloseHandle(handle)
            return True
        # Access denied means the process exists or cannot safely be inspected.
        return ctypes.get_last_error() != 87
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    except PermissionError:
        return True
    return True


def _read_marker(marker: Path) -> str:
    for _ in range(9):
        try:
            return marker.read_text(encoding="utf-8")
        except PermissionError:
            time.sleep(0.01)
    return marker.read_text(encoding="utf-8")


def _inspect(directory: Path) -> int:
    _require_plain(directory)
    if not directory.is_dir():
        raise ValueError(f"Refusing non-directory: {directory}")
    try:
        if str(uuid.UUID(directory.name)) != directory.name:
            raise ValueError("Noncanonical run identifier")
        marker = directory / MARKER
        _require_plain(marker)
        data = json.loads(_read_marker(marker))
        if (
            not isinstance(data, dict)
            or set(data) != {"requestId", "pid"}
            or data["requestId"] != directory.name
            or type(data["pid"]) is not int
            or data["pid"] < 0
        ):
            raise ValueError("Invalid ownership marker")
        for root, dirs, files in os.walk(directory, followlinks=False):
            for name in dirs + files:
                _require_plain(Path(root) / name)
        return int(data["pid"])
    except (OSError, ValueError, TypeError) as exc:
        raise ValueError(
            f"Refusing unowned or unsafe run directory: {directory}"
        ) from exc


def _write_marker(directory: Path, request_id: str, pid: int) -> None:
    temporary = directory / f".marker-{uuid.uuid4()}"
    try:
        with temporary.open("x", encoding="utf-8") as stream:
            json.dump({"requestId": request_id, "pid": pid}, stream)
        for attempt in range(10):
            try:
                os.replace(temporary, directory / MARKER)
                break
            except PermissionError:
                if attempt == 9:
                    raise
                time.sleep(0.01)
    finally:
        if temporary.exists():
            temporary.unlink()


class Run:
    def __init__(self, runtime: Path = RUNTIME) -> None:
        self.runtime = runtime
        self.directory: Path | None = None

    def __enter__(self) -> Path:
        runs = _prepare(self.runtime)
        request_id = str(uuid.uuid4())
        directory = runs / request_id
        staging = self.runtime / f".pending-{request_id}"
        staging.mkdir()
        try:
            _write_marker(staging, request_id, os.getpid())
            staging.rename(directory)
        except OSError:
            shutil.rmtree(staging)
            raise
        self.directory = directory
        return directory

    def __exit__(self, *args: object) -> Literal[False]:
        if self.directory is not None:
            if _inspect(self.directory) != os.getpid():
                raise ValueError("Run ownership changed during execution")
            _write_marker(self.directory, self.directory.name, 0)
        return False


def cleanup_runs(runtime: Path = RUNTIME) -> int:
    runs = _prepare(runtime)
    directories = list(runs.iterdir())
    for directory in directories:
        pid = _inspect(directory)
        if pid and _alive(pid):
            raise ValueError(f"Refusing active run: {directory}")
    for directory in directories:
        pid = _inspect(directory)
        if pid and _alive(pid):
            raise ValueError(f"Refusing active run: {directory}")
        shutil.rmtree(directory)
    return len(directories)


def write_log(
    directory: Path, level: str, stage: str, outcome: str, duration_ms: int | float
) -> None:
    _inspect(directory)
    if (
        level not in LEVELS
        or stage not in STAGES
        or outcome not in OUTCOMES
        or isinstance(duration_ms, bool)
        or not isinstance(duration_ms, (int, float))
        or not math.isfinite(duration_ms)
        or duration_ms < 0
    ):
        raise ValueError("Invalid metadata log fields")
    event: Event = {
        "requestId": directory.name,
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "level": level,
        "stage": stage,
        "outcome": outcome,
        "durationMs": duration_ms,
    }
    log = directory / "events.jsonl"
    if log.exists() or log.is_symlink():
        _require_plain(log)
    with log.open("a", encoding="utf-8") as stream:
        stream.write(json.dumps(event, allow_nan=False) + "\n")


def filter_logs(
    runtime: Path = RUNTIME,
    *,
    since: str | None = None,
    level: str | None = None,
    request_id: str | None = None,
    text: str | None = None,
) -> Iterator[Event]:
    threshold = datetime.fromisoformat(since) if since else None
    if threshold is not None and threshold.utcoffset() is None:
        raise ValueError("Since must include a timezone")
    if level is not None and level not in LEVELS:
        raise ValueError("Invalid log level")
    runs = _prepare(runtime)
    for directory in runs.iterdir():
        _inspect(directory)
        log = directory / "events.jsonl"
        if not log.exists() and not log.is_symlink():
            continue
        _require_plain(log)
        with log.open(encoding="utf-8") as stream:
            for line in stream:
                data = json.loads(line)
                if not isinstance(data, dict) or set(data) != {
                    "requestId",
                    "timestamp",
                    "level",
                    "stage",
                    "outcome",
                    "durationMs",
                }:
                    raise ValueError("Invalid log event")
                if (
                    not isinstance(data["requestId"], str)
                    or data["requestId"] != directory.name
                    or not isinstance(data["level"], str)
                    or data["level"] not in LEVELS
                    or not isinstance(data["stage"], str)
                    or data["stage"] not in STAGES
                    or not isinstance(data["outcome"], str)
                    or data["outcome"] not in OUTCOMES
                    or not isinstance(data["timestamp"], str)
                    or type(data["durationMs"]) not in (int, float)
                    or not math.isfinite(data["durationMs"])
                    or data["durationMs"] < 0
                ):
                    raise ValueError("Invalid log event")
                event: Event = {
                    "requestId": data["requestId"],
                    "timestamp": data["timestamp"],
                    "level": data["level"],
                    "stage": data["stage"],
                    "outcome": data["outcome"],
                    "durationMs": data["durationMs"],
                }
                timestamp = datetime.fromisoformat(event["timestamp"])
                if timestamp.utcoffset() is None:
                    raise ValueError("Invalid log timestamp")
                if threshold and timestamp < threshold:
                    continue
                if level and event["level"] != level:
                    continue
                if request_id and event["requestId"] != request_id:
                    continue
                if text and text not in json.dumps(event):
                    continue
                yield event
