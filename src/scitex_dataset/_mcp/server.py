#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# File: src/scitex_dataset/_mcp/server.py

"""MCP server for scitex-dataset.

Tool definitions live in ``_mcp/_tools/`` and are registered via
``register_all_tools(mcp)``. This module is a thin shim: FastMCP init,
tool registration, resource endpoint, and the ``__main__`` entry.

Usage::

    fastmcp run scitex_dataset._mcp.server:mcp
    # or
    scitex-dataset mcp start
"""

from importlib.metadata import PackageNotFoundError, metadata
from pathlib import Path

try:
    from fastmcp import FastMCP
except ImportError as exc:
    raise ImportError(
        "fastmcp not installed. MCP support needs it: pip install scitex-dataset[mcp]"
    ) from exc

from .._branding import get_mcp_instructions, get_mcp_server_name
from ._tools import register_all_tools

mcp = FastMCP(
    name=get_mcp_server_name(),
    instructions=get_mcp_instructions(),
)

register_all_tools(mcp)


def _readme(package_dir: Path) -> str:
    """Prefer current checkout edits, otherwise read the wheel description."""
    if package_dir.parent.name == "src":
        root = package_dir.parent.parent
        if (root / "pyproject.toml").is_file() and (root / "README.md").is_file():
            return (root / "README.md").read_text(encoding="utf-8")
    try:
        description = metadata("scitex-dataset").get("Description")
    except PackageNotFoundError:
        description = None
    if description:
        return description
    return "scitex-dataset: Unified interface for scientific dataset discovery."


@mcp.resource("scitex-dataset://readme")
def get_readme() -> str:
    """Get package README."""
    return _readme(Path(__file__).parent.parent)


if __name__ == "__main__":
    mcp.run()

# EOF
