from pathlib import Path

from scripts.targets import build


def test_build_compiles_without_writing_bytecode(
    tmp_path: Path, monkeypatch, capsys
) -> None:
    source_root = tmp_path / "src"
    source_root.mkdir()
    (source_root / "app.py").write_text("value = 42\n", encoding="utf-8")
    monkeypatch.setattr(build, "SOURCE_ROOT", source_root)

    assert build.main() == 0
    assert "Compiled 1 Python source files" in capsys.readouterr().out
    assert not list(source_root.rglob("__pycache__"))


def test_build_reports_syntax_errors(tmp_path: Path, monkeypatch, capsys) -> None:
    source_root = tmp_path / "src"
    source_root.mkdir()
    (source_root / "broken.py").write_text("def broken(:\n", encoding="utf-8")
    monkeypatch.setattr(build, "SOURCE_ROOT", source_root)

    assert build.main() == 1
    error = capsys.readouterr().err
    assert "Syntax error in" in error
    assert "line 1" in error
