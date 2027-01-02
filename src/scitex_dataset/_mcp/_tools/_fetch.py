#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# File: src/scitex_dataset/_mcp/_tools/_fetch.py

"""Per-source ``<src>_fetch`` MCP tools (catalog sources)."""

from typing import Any, Dict, List


def register_fetch_tools(mcp) -> None:
    """Register the 10 catalog-source ``<src>_fetch`` tools."""

    @mcp.tool()
    def openneuro_fetch(
        max_datasets: int = 100,
        batch_size: int = 100,
    ) -> List[Dict[str, Any]]:
        """List OpenNeuro BIDS studies, including MRI, EEG, MEG and PET.

        Returns metadata only. Use filter_results on the returned list.
        """
        from ...neuroscience.openneuro import fetch_all_datasets, format_dataset

        raw = fetch_all_datasets(
            batch_size=batch_size,
            max_datasets=max_datasets if max_datasets > 0 else None,
        )
        return [format_dataset(ds) for ds in raw]

    @mcp.tool()
    def dandi_fetch(max_datasets: int = 100) -> List[Dict[str, Any]]:
        """List DANDI Archive records for neurophysiology and imaging studies.

        Returns metadata only. Use filter_results on the returned list.
        """
        from ...neuroscience.dandi import fetch_all_datasets, format_dataset

        raw = fetch_all_datasets(
            max_datasets=max_datasets if max_datasets > 0 else None
        )
        return [format_dataset(ds) for ds in raw]

    @mcp.tool()
    def physionet_fetch(max_datasets: int = 100) -> List[Dict[str, Any]]:
        """List PhysioNet databases, including ECG, EEG and waveform collections.

        Returns metadata only. Use filter_results on the returned list.
        """
        from ...neuroscience.physionet import fetch_all_datasets, format_dataset

        raw = fetch_all_datasets(
            max_datasets=max_datasets if max_datasets > 0 else None
        )
        return [format_dataset(ds) for ds in raw]

    @mcp.tool()
    def zenodo_fetch(
        query: str = "",
        max_datasets: int = 100,
    ) -> List[Dict[str, Any]]:
        """Search Zenodo datasets with the optional query string.

        Returns metadata only. Use max_datasets to limit the results.
        """
        from ...general.zenodo import fetch_all_datasets, format_dataset

        raw = fetch_all_datasets(
            query=query,
            max_datasets=max_datasets if max_datasets > 0 else None,
        )
        return [format_dataset(ds) for ds in raw]

    @mcp.tool()
    def figshare_fetch(
        query: str = "",
        max_datasets: int = 100,
    ) -> List[Dict[str, Any]]:
        """Search Figshare datasets with the optional query string.

        Returns metadata only. Use max_datasets to limit the results.
        """
        from ...general.figshare import fetch_all_datasets, format_dataset

        raw = fetch_all_datasets(
            query=query,
            max_datasets=max_datasets if max_datasets > 0 else None,
        )
        return [format_dataset(ds) for ds in raw]

    @mcp.tool()
    def openml_fetch(max_datasets: int = 100) -> List[Dict[str, Any]]:
        """List OpenML datasets for machine learning, including tabular benchmarks.

        Returns metadata only. Use filter_results on the returned list.
        """
        from ...general.openml import fetch_all_datasets, format_dataset

        raw = fetch_all_datasets(
            max_datasets=max_datasets if max_datasets > 0 else None
        )
        return [format_dataset(ds) for ds in raw]

    @mcp.tool()
    def moleculenet_fetch(max_datasets: int = 100) -> List[Dict[str, Any]]:
        """List benchmarks from the bundled MoleculeNet catalog.

        Returns metadata only. Use filter_results on the returned list.
        """
        from ...pharmacology.moleculenet import fetch_all_datasets, format_dataset

        raw = fetch_all_datasets(
            max_datasets=max_datasets if max_datasets > 0 else None
        )
        return [format_dataset(ds) for ds in raw]

    @mcp.tool()
    def geo_fetch(max_datasets: int = 100) -> List[Dict[str, Any]]:
        """List gene expression records from NCBI GEO.

        Returns metadata only. Use filter_results on the returned list.
        """
        from ...biology.geo import fetch_all_datasets, format_dataset

        raw = fetch_all_datasets(
            max_datasets=max_datasets if max_datasets > 0 else None
        )
        return [format_dataset(ds) for ds in raw]

    @mcp.tool()
    def chembl_fetch(max_datasets: int = 100) -> List[Dict[str, Any]]:
        """List ChEMBL assay records.

        Returns metadata only. Use filter_results on the returned list.
        """
        from ...pharmacology.chembl import fetch_all_datasets, format_dataset

        raw = fetch_all_datasets(
            max_datasets=max_datasets if max_datasets > 0 else None
        )
        return [format_dataset(ds) for ds in raw]

    @mcp.tool()
    def clinicaltrials_fetch(max_datasets: int = 100) -> List[Dict[str, Any]]:
        """List ClinicalTrials.gov study records.

        Returns metadata only. Use filter_results on the returned list.
        """
        from ...medical.clinicaltrials import fetch_all_datasets, format_dataset

        raw = fetch_all_datasets(
            max_datasets=max_datasets if max_datasets > 0 else None
        )
        return [format_dataset(ds) for ds in raw]


__all__ = ["register_fetch_tools"]

# EOF
