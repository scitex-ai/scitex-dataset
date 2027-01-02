#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# File: src/scitex_dataset/_mcp/_tools/_reference_files.py

"""Checksum-verified file fetch + reference-file registry MCP tools."""

from typing import Any, Dict, List, Optional


def register_reference_tools(mcp) -> None:
    """Register ``fetch_file`` / ``fetch_reference`` / ``list_references``."""

    @mcp.tool()
    def fetch_file(
        url: str,
        sha256: str,
        dest_dir: str,
        filename: Optional[str] = None,
        timeout: float = 60.0,
        replace: bool = False,
    ) -> Dict[str, Any]:
        """Fetch one file by URL and verify its SHA-256.

        A matching file in dest_dir is reused. A different file is kept
        unless replace=True and the new download passes verification.
        The result includes path, size_bytes, sha256, url and cached.
        """
        from ..._fetch_file import fetch_file as _fetch_file

        return _fetch_file(
            url,
            sha256,
            dest_dir,
            filename,
            timeout=timeout,
            replace=replace,
        ).to_dict()

    @mcp.tool()
    def fetch_reference(
        name: str,
        dest_dir: str,
        timeout: float = 60.0,
        replace: bool = False,
    ) -> Dict[str, Any]:
        """Fetch a registered dataset into dest_dir and verify each file.

        Pass an id from list_references as name. For mnist, the result is
        one record with path, license and citation. For mnist-idx, read
        the four records in the files list. Load the saved files separately.
        """
        from ...general.reference import fetch_reference as _fetch_reference

        fetched = _fetch_reference(name, dest_dir, timeout=timeout, replace=replace)
        if isinstance(fetched, list):
            # A multi-file entry: one provenance record per file.
            return {"files": [record.to_dict() for record in fetched]}
        return fetched.to_dict()

    @mcp.tool()
    def list_references() -> List[Dict[str, Any]]:
        """List registered reference datasets with their ids, licenses and citations.

        For a single file, read url, sha256 and size_bytes on the entry.
        For multi-file datasets, read these fields on each item in files.
        """
        from ...general.reference import list_references as _list_references

        return _list_references()


__all__ = ["register_reference_tools"]

# EOF
