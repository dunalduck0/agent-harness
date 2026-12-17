import json
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pytest

from agent.runtime import cli
from utils.run_state import Run, cleanup_runs


def test_concurrent_runs_isolated(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(cli, "Run", lambda: Run(tmp_path))
    monkeypatch.setattr(cli, "ask_llm_once", lambda *_: "sensitive-answer")
    with ThreadPoolExecutor(max_workers=2) as pool:
        results = list(
            pool.map(
                lambda _: cli.main(
                    ["--provider", "Fake", "--message", "sensitive-prompt"]
                ),
                range(2),
            )
        )
    assert results == [0, 0]
    runs = list((tmp_path / "runs").iterdir())
    assert len(runs) == 2
    assert runs[0].name != runs[1].name
    for run in runs:
        log = (run / "events.jsonl").read_text()
        assert "sensitive-prompt" not in log
        assert "sensitive-answer" not in log
        events = [json.loads(line) for line in log.splitlines()]
        assert all(event["requestId"] == run.name for event in events)


def test_no_sensitive_logs(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(cli, "Run", lambda: Run(tmp_path))
    monkeypatch.setattr(cli, "ask_llm_once", lambda *_: "secret-response")
    assert cli.main(["--provider", "Fake", "--message", "secret-message"]) == 0
    log = next((tmp_path / "runs").glob("*/events.jsonl")).read_text()
    assert "secret-message" not in log
    assert "secret-response" not in log


def test_stop_preserves_saved_key(tmp_path: Path) -> None:
    runtime = tmp_path / "runtime"
    key_path = tmp_path / "local" / "Groq" / "api-key.txt"
    key_path.parent.mkdir(parents=True)
    key_path.write_text("synthetic-ciphertext")
    with Run(runtime):
        pass
    assert cleanup_runs(runtime) == 1
    assert key_path.read_text() == "synthetic-ciphertext"
