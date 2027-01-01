"""Check the index plan without building the index."""

from click.testing import CliRunner

from scitex_dataset._cli import main
from scitex_dataset._sources import CATALOG_SOURCES


def test_default_preview_lists_catalog_sources():
    # Arrange
    args = ["db", "build", "--dry-run"]
    # Act
    result = CliRunner().invoke(main, args)
    # Assert
    assert (
        result.exit_code,
        result.output.strip().endswith(f"(sources={CATALOG_SOURCES})"),
    ) == (0, True)


def test_preview_preserves_selected_source_order():
    # Arrange
    args = ["db", "build", "--yes", "--dry-run", "-s", "dandi", "-s", "gin"]
    # Act
    result = CliRunner().invoke(main, args)
    # Assert
    assert (
        result.exit_code,
        result.output.strip().endswith("(sources=['dandi', 'gin'])"),
    ) == (0, True)
