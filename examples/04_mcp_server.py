#!/usr/bin/env python3
"""Call two registered MCP tools locally with scitex-dataset[mcp].

Run python examples/04_mcp_server.py. The sample needs no external service.
With scitex-session installed it also saves the result in the run directory.
"""

import asyncio
import json
from pathlib import Path

from fastmcp import Client

from scitex_dataset._mcp.server import mcp

try:
    import scitex_session as stx
except ModuleNotFoundError as exc:
    if exc.name != "scitex_session":
        raise
    stx = None


async def call_tools():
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
        names = [record["name"] for record in result.data]
        print("MRI datasets:", names)
        return {"source_count": sources.data["count"], "mri": names}


if stx is not None:

    @stx.session
    def main(CONFIG=stx.INJECTED):
        """Run the local client and save its summary."""
        summary = asyncio.run(call_tools())
        output = Path(CONFIG.SDIR_RUN) / "summary.json"
        output.write_text(json.dumps(summary, indent=2), encoding="utf-8")
        return 0


if __name__ == "__main__":
    if stx is None:
        asyncio.run(call_tools())
    else:
        main()
