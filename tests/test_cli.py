"""Tests for the command-line interface."""

import pytest

from marlowe_finch.cli import EXIT_ERROR, main


def test_help_exits_with_zero(capsys):
    with pytest.raises(SystemExit) as exit_info:
        main(["--help"])
    assert exit_info.value.code == 0
    assert "ingest" in capsys.readouterr().out


def test_unknown_command_exits_with_usage_error():
    with pytest.raises(SystemExit) as exit_info:
        main(["nonsense"])
    assert exit_info.value.code == 2


def test_missing_input_returns_error_code(tmp_path, monkeypatch, capsys):
    monkeypatch.chdir(tmp_path)
    assert main(["ingest"]) == EXIT_ERROR
    assert "error:" in capsys.readouterr().err


def test_report_without_sql_folder_returns_error_code(tmp_path, monkeypatch, capsys):
    monkeypatch.chdir(tmp_path)
    assert main(["report"]) == EXIT_ERROR
    assert "error:" in capsys.readouterr().err
