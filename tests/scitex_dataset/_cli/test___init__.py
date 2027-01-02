"""Check recursive help and the shared scitex-sdk API listing."""

import json

import pytest
from click.testing import CliRunner

from scitex_dataset._cli import main


@pytest.fixture(scope="module")
def recursive_help():
    result = CliRunner().invoke(main, ["--help-recursive"])
    assert result.exit_code == 0, result.output
    return set(result.output.splitlines())


def test_recursive_help_lists_only_visible_root_commands(recursive_help):
    # Arrange
    expected = {name for name, cmd in main.commands.items() if not cmd.hidden}
    # Act
    listed = {
        name for name in main.commands if f"scitex-dataset {name}" in recursive_help
    }
    # Assert
    assert listed == expected


def test_recursive_help_keeps_nested_fetch_command(recursive_help):
    # Arrange
    command = "scitex-dataset neuroscience openneuro fetch"
    # Act
    listed = command in recursive_help
    # Assert
    assert listed


def test_old_fetch_command_still_points_to_the_current_command():
    # Arrange
    runner = CliRunner()
    # Act
    result = runner.invoke(main, ["fetch-openneuro"])
    # Assert
    assert "scitex-dataset neuroscience openneuro fetch" in result.output


@pytest.fixture(scope="module")
def listing():
    result = CliRunner().invoke(main, ["api", "list", "--format", "json"])
    assert result.exit_code == 0, result.output
    return json.loads(result.output)


def test_api_list_shows_every_declared_rest_operation(listing):
    # Arrange
    from scitex_dataset._rest import OPERATIONS

    expected = {op.operation_id for op in OPERATIONS}
    # Act
    listed = {e["operation_id"] for e in listing["entries"] if e["kind"] == "operation"}
    # Assert
    assert listed == expected


def test_every_declared_operation_has_its_mcp_twin_served(listing):
    # Arrange
    ops = [e for e in listing["entries"] if e["kind"] == "operation"]
    # Act
    served = [e["mcp_twin_served"] for e in ops]
    # Assert
    assert served and all(served)


def test_api_list_includes_the_mcp_tools_of_the_package(listing):
    # Arrange
    tools = [e for e in listing["entries"] if e["kind"] == "mcp"]
    # Act
    derived = {e["name"] for e in tools if e["derived_from_operation"]}
    # Assert
    assert "dataset_datasets_list" in derived
