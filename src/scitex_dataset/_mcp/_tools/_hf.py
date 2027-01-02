#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# File: src/scitex_dataset/_mcp/_tools/_hf.py

"""HuggingFace on-demand MCP tools."""

from typing import Any, Dict, List, Optional


def register_hf_tools(mcp) -> None:
    """Register the four standalone ``huggingface_*`` tools."""

    @mcp.tool()
    def huggingface_fetch(
        repo_id: str,
        local_dir: Optional[str] = None,
        repo_type: str = "dataset",
        max_workers: int = 4,
        hf_home_override: Optional[str] = None,
    ) -> str:
        """Download a Hugging Face dataset or model snapshot.

        Set local_dir to choose the Hub cache. The returned path points to
        the snapshot inside it. For one file, use huggingface_download_file.
        """
        from ...general.huggingface import fetch_dataset

        result_path = fetch_dataset(
            repo_id=repo_id,
            local_dir=local_dir,
            repo_type=repo_type,
            max_workers=max_workers,
            hf_home_override=hf_home_override,
        )
        return str(result_path)

    @mcp.tool()
    def huggingface_search(
        query: str,
        limit: int = 50,
    ) -> List[Dict[str, Any]]:
        """Search Hugging Face datasets by keyword and return metadata.

        Use limit to cap the number of records. The default is 50.
        """
        from ...general.huggingface import search_hub

        return search_hub(query=query, limit=limit)

    @mcp.tool()
    def huggingface_info(
        repo_id: str,
        repo_type: str = "dataset",
    ) -> Dict[str, Any]:
        """Get Hugging Face metadata for a dataset or model.

        Set repo_type to "model" for models. Check the returned repository
        URL for the license and file sizes.
        """
        from ...general.huggingface import dataset_info

        return dataset_info(repo_id=repo_id, repo_type=repo_type)

    @mcp.tool()
    def huggingface_download_file(
        repo_id: str,
        filename: str,
        local_dir: Optional[str] = None,
        repo_type: str = "dataset",
    ) -> str:
        """Download one file from a Hugging Face dataset or model.

        Set local_dir to choose the Hub cache. Use the returned file path
        to open the file inside the cached snapshot.
        """
        from ...general.huggingface import download_file

        result_path = download_file(
            repo_id=repo_id,
            filename=filename,
            local_dir=local_dir,
            repo_type=repo_type,
        )
        return str(result_path)


__all__ = ["register_hf_tools"]

# EOF
