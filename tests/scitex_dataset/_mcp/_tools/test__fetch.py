"""Check the catalog tools as seen by an MCP client."""

import asyncio

import pytest
from fastmcp import Client, FastMCP

from scitex_dataset._mcp._tools._fetch import register_fetch_tools


@pytest.fixture(scope="module")
def catalog_tools():
    server = FastMCP("catalog")
    register_fetch_tools(server)

    async def discover():
        async with Client(server) as client:
            return await client.list_tools()

    return asyncio.run(discover())


def test_register_fetch_tools_attaches_ten_catalog_tools(catalog_tools):
    # Arrange
    expected = 10
    # Act
    count = len(catalog_tools)
    # Assert
    assert count == expected


def test_register_fetch_tools_attaches_only_fetch_suffixed_names(catalog_tools):
    # Arrange
    suffix = "_fetch"
    # Act
    names = [tool.name for tool in catalog_tools]
    # Assert
    assert all(name.endswith(suffix) for name in names)


def test_catalog_descriptions_distinguish_metadata_from_files(catalog_tools):
    # Arrange
    expected = "metadata only"
    # Act
    unclear = [
        tool.name for tool in catalog_tools if expected not in tool.description.lower()
    ]
    # Assert
    assert unclear == []
