"""Only protocol messages may appear on the MCP server's stdout."""

import subprocess
import sys

from click.testing import CliRunner

from scitex_dataset._cli import main


def test_start_without_requests_writes_nothing_to_stdout():
    # Arrange
    command = [sys.executable, "-m", "scitex_dataset", "mcp", "start"]
    # Act
    result = subprocess.run(
        command, input=b"", capture_output=True, timeout=30, check=True
    )
    # Assert
    assert result.stdout == b""


def test_start_dry_run_still_prints_the_plan():
    # Arrange
    runner = CliRunner()
    # Act
    result = runner.invoke(main, ["mcp", "start", "--dry-run"])
    # Assert
    assert "stdio transport" in result.stdout
