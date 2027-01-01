#!/usr/bin/env python3
"""Call two registered MCP tools locally with scitex-dataset[mcp].

Run python examples/04_mcp_server.py. The sample needs no external service.
"""

import asyncio

from fastmcp import Client

from scitex_dataset._mcp.server import mcp


async def main():
    """List the sources and filter two example records in memory."""
    records = [
        {"name": "ds-001", "primary_modality": "mri", "n_subjects": 10},
        {"name": "ds-002", "primary_modality": "eeg", "n_subjects": 5},
    ]
    async with Client(mcp) as client:
        sources = await client.call_tool("list_sources", {})
        print("Registered sources:", sources.data["count"])
        result = await client.call_tool(
            "filter_results", {"datasets": records, "modality": "mri"}
        )
        print("MRI datasets:", [record["name"] for record in result.data])


if __name__ == "__main__":
    asyncio.run(main())
