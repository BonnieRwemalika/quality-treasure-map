"""
Tests for the national expansion CLI commands:
  - --state flag on `run`
  - `add-state` scaffolding command
  - `state-status` listing command
"""

import os

import pytest
from click.testing import CliRunner

from cli import cli


# ---------------------------------------------------------------------------
# Basic introspection tests (no side effects)
# ---------------------------------------------------------------------------


def test_cli_has_state_flag():
    """The `run` command should accept a --state option."""
    runner = CliRunner()
    result = runner.invoke(cli, ["run", "--help"])
    assert result.exit_code == 0
    assert "--state" in result.output


def test_cli_has_add_state():
    """`add-state` command should be registered in the CLI group."""
    runner = CliRunner()
    result = runner.invoke(cli, ["add-state", "--help"])
    assert result.exit_code == 0
    assert "Scaffold" in result.output or "scaffold" in result.output.lower()


def test_cli_has_state_status():
    """`state-status` command should be registered in the CLI group."""
    runner = CliRunner()
    result = runner.invoke(cli, ["state-status", "--help"])
    assert result.exit_code == 0


# ---------------------------------------------------------------------------
# Functional tests
# ---------------------------------------------------------------------------


def test_cli_run_defaults_to_ma(tmp_path):
    """Running `run --skip-push` without --state should default to MA and complete."""
    db_path = str(tmp_path / "test.db")
    runner = CliRunner()
    result = runner.invoke(cli, ["run", "--skip-push", "--db-path", db_path])
    # Should complete without error
    assert result.exit_code == 0, result.output
    assert "Pipeline complete" in result.output


def test_cli_add_state_scaffolds(tmp_path):
    """add-state XX should create the expected scaffold files in pipeline/states/xx/."""
    import shutil

    runner = CliRunner()
    # Use a unique throwaway state code unlikely to clash with real adapters
    test_code = "XX"

    # Determine where the adapter would be created
    import pipeline.states as ps_pkg
    states_dir = os.path.dirname(os.path.abspath(ps_pkg.__file__))
    target_dir = os.path.join(states_dir, test_code.lower())

    # Clean up any pre-existing scaffold from a previous run
    if os.path.exists(target_dir):
        shutil.rmtree(target_dir)

    try:
        result = runner.invoke(cli, ["add-state", test_code])
        assert result.exit_code == 0, result.output
        assert "Created" in result.output
        # Verify the four scaffold files exist
        for fname in ("__init__.py", "config.yaml", "birth_report.py", "medicaid.py"):
            assert os.path.exists(os.path.join(target_dir, fname)), f"Missing {fname}"
    finally:
        # Clean up the scaffold regardless of test outcome
        if os.path.exists(target_dir):
            shutil.rmtree(target_dir)


def test_cli_state_status_shows_ma():
    """state-status should list MA (the only registered state adapter)."""
    runner = CliRunner()
    result = runner.invoke(cli, ["state-status"])
    assert result.exit_code == 0, result.output
    # MA should appear in the output
    assert "MA" in result.output
