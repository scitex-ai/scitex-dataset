"""The README resource follows the package, not the surrounding directory."""

import asyncio
from importlib.metadata import metadata
from pathlib import Path

from fastmcp import Client

from scitex_dataset._mcp.server import _readme, mcp


async def _read_resource():
    async with Client(mcp) as client:
        contents = await client.read_resource("scitex-dataset://readme")
    return contents[0].text


def test_checkout_resource_returns_current_readme():
    # Arrange
    root = Path(__file__).resolve().parents[3]
    # Act
    text = asyncio.run(_read_resource())
    # Assert
    assert text == (root / "README.md").read_text(encoding="utf-8")


def test_installed_readme_uses_distribution_instead_of_neighbor(tmp_path):
    # Arrange
    package = tmp_path / "site-packages" / "scitex_dataset"
    package.mkdir(parents=True)
    (tmp_path / "README.md").write_text("Unrelated project", encoding="utf-8")
    # Act
    text = _readme(package)
    # Assert
    assert text == metadata("scitex-dataset")["Description"]
