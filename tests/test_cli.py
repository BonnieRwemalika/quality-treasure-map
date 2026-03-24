import pytest
from click.testing import CliRunner
from cli import cli


def test_cli_help():
    runner = CliRunner()
    result = runner.invoke(cli, ["--help"])
    assert result.exit_code == 0
    assert "collect" in result.output
    assert "transform" in result.output
    assert "score" in result.output
    assert "push" in result.output
    assert "run" in result.output
    assert "export" in result.output


def test_cli_run_with_test_db(tmp_path):
    runner = CliRunner()
    db_path = str(tmp_path / "test.db")
    result = runner.invoke(cli, ["run", "--db-path", db_path, "--skip-push"])
    assert result.exit_code == 0
    assert "Pipeline complete" in result.output
