from __future__ import annotations

import io
import json
import subprocess
import sys
from pathlib import Path
from unittest.mock import patch

from scripts.checks.dependency_audit import locked_packages, query_advisories

ROOT = Path(__file__).resolve().parents[2]
AUDIT = ROOT / "scripts" / "checks" / "dependency_audit.py"


def run_audit(*args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, str(AUDIT), *args],
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=False,
    )


def test_workflow_triggers_and_offline_checks() -> None:
    workflow = (ROOT / ".github" / "workflows" / "check.yml").read_text()
    assert "push:" in workflow
    assert "pull_request:" in workflow
    assert "schedule:" in workflow
    assert "New-NetFirewallRule" in workflow
    assert "-Direction Outbound -Action Block -Profile Any" in workflow
    assert "finally {" in workflow
    assert "--no-python-downloads" in workflow
    assert "UV_DEFAULT_INDEX: https://packagefeedproxy.microsoft.io/pypi/simple" in (
        workflow
    )
    assert "--check-quality" in workflow
    assert "--refresh" in workflow


def test_stale_quality_date_fails(tmp_path: Path) -> None:
    quality = tmp_path / "quality.md"
    quality.write_text("Last verified: 2000-01-01\n", encoding="utf-8")
    result = run_audit("--check-quality", str(quality))
    assert result.returncode != 0
    assert "seven days" in result.stderr


def test_malformed_snapshot_fails(tmp_path: Path) -> None:
    snapshot = tmp_path / "snapshot.json"
    snapshot.write_text('{"schemaVersion": 1}', encoding="utf-8")
    result = run_audit("--snapshot", str(snapshot))
    assert result.returncode != 0
    assert "snapshot" in result.stderr.lower()


def test_snapshot_must_cover_every_locked_version(tmp_path: Path) -> None:
    data = json.loads(
        (ROOT / "docs" / "references" / "python-advisories.json").read_text(
            encoding="utf-8"
        )
    )
    data["packages"].pop()
    snapshot = tmp_path / "snapshot.json"
    snapshot.write_text(json.dumps(data), encoding="utf-8")
    result = run_audit("--snapshot", str(snapshot))
    assert result.returncode != 0
    assert "exact locked package versions" in result.stderr


def test_snapshot_reports_known_advisories(tmp_path: Path) -> None:
    data = json.loads(
        (ROOT / "docs" / "references" / "python-advisories.json").read_text(
            encoding="utf-8"
        )
    )
    for package in data["packages"]:
        package["advisories"] = []
    data["packages"][0]["advisories"] = ["TEST-ADVISORY"]
    snapshot = tmp_path / "snapshot.json"
    snapshot.write_text(json.dumps(data), encoding="utf-8")
    result = run_audit("--snapshot", str(snapshot))
    assert result.returncode != 0
    assert "TEST-ADVISORY" in result.stderr


def test_refresh_rejects_unexpected_osv_response() -> None:
    with patch("urllib.request.urlopen", return_value=io.BytesIO(b'{"error":"bad"}')):
        try:
            query_advisories({"name": "example", "version": "1"})
        except ValueError as exc:
            assert "invalid or incomplete" in str(exc)
        else:
            raise AssertionError("Unexpected OSV responses must fail closed")


def test_audit_rejects_other_registries(tmp_path: Path) -> None:
    lock = tmp_path / "uv.lock"
    lock.write_text(
        '[[package]]\nname = "example"\nversion = "1"\n'
        'source = { registry = "https://private.example/simple/" }\n',
        encoding="utf-8",
    )
    try:
        locked_packages(lock)
    except ValueError as exc:
        assert "unsupported locked package source" in str(exc)
    else:
        raise AssertionError("Non-PyPI registries must not be audited as PyPI")


def test_approved_feed_uses_pypi_advisory_identity(tmp_path: Path) -> None:
    lock = tmp_path / "uv.lock"
    lock.write_text(
        '[[package]]\nname = "pytest"\nversion = "9.0.3"\n'
        'source = { registry = "https://packagefeedproxy.microsoft.io/pypi/simple" }\n',
        encoding="utf-8",
    )
    assert locked_packages(lock) == [{"name": "pytest", "version": "9.0.3"}]


def test_docs_generation_is_deterministic(tmp_path: Path) -> None:
    checks = tmp_path / "scripts" / "checks"
    checks.mkdir(parents=True)
    (tmp_path / "docs" / "generated").mkdir(parents=True)
    (tmp_path / "src").mkdir()
    generator = checks / "docs_generate.py"
    generator.write_bytes(
        (ROOT / "scripts" / "checks" / "docs_generate.py").read_bytes()
    )
    (tmp_path / "scripts" / "run.py").write_text(
        'TARGETS = {"check", "docs"}\n', encoding="utf-8"
    )
    (tmp_path / "src" / "example.py").write_text(
        "def example(value: str) -> str:\n    return value\n", encoding="utf-8"
    )
    command = [sys.executable, str(generator)]
    first = subprocess.run(command, cwd=tmp_path, capture_output=True, check=False)
    assert first.returncode == 0
    document = (tmp_path / "docs" / "generated" / "api.md").read_bytes()
    assert b"example(value: str) -> str" in document
    second = subprocess.run(command, cwd=tmp_path, capture_output=True, check=False)
    assert second.returncode == 0
    assert (tmp_path / "docs" / "generated" / "api.md").read_bytes() == document
