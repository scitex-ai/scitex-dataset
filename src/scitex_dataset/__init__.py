#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# Timestamp: "2026-01-29 22:30:00 (ywatanabe)"
# File: src/scitex_dataset/__init__.py

"""
SciTeX Dataset - Unified interface for scientific dataset discovery.

Domains:

- neuroscience:    OpenNeuro, DANDI, PhysioNet
- general:         Scientific Data, Zenodo, Figshare, OpenML, HuggingFace
- biology:         GEO (Gene Expression Omnibus)
- pharmacology:    ChEMBL, MoleculeNet
- medical:         ClinicalTrials.gov
- ai-for-science: CORE-Bench, BixBench, BioMysteryBench (agentic
  reproducibility / bioinformatics / biology cohorts —
  ``download | prepare | standardize`` verb tree)

Usage:
    >>> from scitex_dataset import neuroscience
    >>> datasets = neuroscience.fetch_all_datasets(max_datasets=10)

    >>> # Or direct import for convenience
    >>> from scitex_dataset import fetch_all_datasets, search_datasets

    >>> # Local database for fast searching
    >>> from scitex_dataset import database as db
    >>> db.build()  # Fetch all sources and index
    >>> results = db.search("alzheimer EEG", min_subjects=20)

    >>> # Prepare an agentic benchmark (standardize only — safe, fast)
    >>> from scitex_dataset import ai_for_science
    >>> paths = ai_for_science.resolve_paths("corebench")
    >>> ai_for_science.corebench.standardize(
    ...     raw_dir=paths.raw_dir,
    ...     for_solver_dir=paths.for_solver_dir,
    ...     eval_dir=paths.eval_dir,
    ... )
"""

from __future__ import annotations

try:
    from importlib.metadata import PackageNotFoundError
    from importlib.metadata import version as _v

    try:
        __version__ = _v("scitex-dataset")
    except PackageNotFoundError:
        __version__ = "0.0.0+local"
    del _v, PackageNotFoundError
except ImportError:  # pragma: no cover — only on ancient Pythons
    __version__ = "0.0.0+local"
# Domain submodules
from . import _api as _api  # noqa: F401
from . import (
    ai_for_science,
    biology,
    database,
    general,
    medical,
    neuroscience,
    pharmacology,
)

# Per-source ``<src>_fetch`` / ``<src>_format`` aliases — give every MCP
# tool a matching Python callable for the audit-mcp-tools § 6 parity
# check. See _api.py for the explicit list.
from ._api import (  # noqa: F401
    biomysterybench_standardize,
    bixbench_standardize,
    chembl_fetch,
    clinicaltrials_fetch,
    corebench_standardize,
    dandi_fetch,
    download_dataset,
    fetch_file,
    fetch_reference,
    figshare_fetch,
    geo_fetch,
    gin_download,
    gin_fetch,
    gin_info,
    gin_search,
    huggingface_download_file,
    huggingface_fetch,
    huggingface_info,
    huggingface_search,
    list_references,
    moleculenet_fetch,
    openml_fetch,
    openneuro_fetch,
    physionet_fetch,
    zenodo_fetch,
)
from ._fetch_file import FetchError, FetchRecord  # noqa: F401

# Provenance record + error type returned/raised by ``fetch_file`` /
# ``fetch_reference`` (importable from the root; not MCP tools).
from ._definition import (
    DefinitionCheck,
    check_dataset_definition,
    create_dataset_definition,
    lock_dataset,
    read_dataset_definition,
    sign_dataset_definition,
)
from ._file_manifest import (
    create_file_manifest,
    replay_file_manifest,
    validate_file_manifest,
)

# Raised by the catalog walks (``<src>_fetch``) instead of returning a
# silently truncated or empty catalog; see ``_http``.
from ._http import (  # noqa: F401
    CatalogFetchError,
    CatalogRecords,
    IncompleteCatalogWarning,
)

# The API operations as Python functions, 1:1 with the REST operations at
# /api/v1/dataset/ and the MCP tools dataset_<resource>_<verb>.
from ._operations import (  # noqa: F401
    cache_entries_get,
    curated_datasets_get,
    curated_datasets_list,
    datasets_get,
    datasets_list,
    jobs_get,
    project_datasets_create,
    project_datasets_fetch,
    project_datasets_list,
)

# DB-level aliases for MCP parity (`dataset_db_*` tools).
from .database import build as db_build  # noqa: F401
from .database import get_stats as db_show_stats  # noqa: F401
from .database import search as db_search  # noqa: F401

# Convenience exports from neuroscience.openneuro (primary source)
from .neuroscience.openneuro import (
    OPENNEURO_API,
    fetch_all_datasets,
    fetch_datasets,
    format_dataset,
)
from .search import search_datasets, sort_datasets


def list_sources() -> dict:
    """Return the source registry — matches ``list_sources`` MCP tool."""
    from ._sources import SOURCE_INFO

    return {"sources": SOURCE_INFO, "count": len(SOURCE_INFO)}


def filter_results(datasets, **kwargs):
    """Filter and rank dataset dicts. Omit limit for all matches or use 0 for none."""
    from .search import search_datasets as _search
    from .search import sort_datasets as _sort

    sort_by = kwargs.pop("sort_by", "downloads")
    limit = kwargs.pop("limit", None)
    out = _search(datasets, **kwargs)
    out = _sort(out, by=sort_by, descending=True)
    return out[:limit] if limit is not None else out


# Public Python API surface — kept in lock-step with the MCP tool set
# under `_mcp/_tools/` so `scitex-dev ecosystem audit-mcp-tools` § 6
# parity passes without skip_rules masking.
#
# The domain submodules (``neuroscience``, ``biology``, …) and the
# ``database`` module remain importable via ordinary attribute access
# (``scitex_dataset.biology.fetch_all_datasets``) — they are simply
# excluded from ``__all__`` so the audit doesn't flatten their
# convenience re-exports into a second, MCP-less Python surface. The
# bare convenience aliases ``fetch_*`` / ``format_dataset`` / ``search_*``
# / ``sort_*`` are likewise omitted: they are OpenNeuro-only shortcuts
# that masquerade as domain-level functions and have no matching MCP
# tool; the source-explicit ``openneuro_fetch`` is the supported entry.
__all__ = [
    "__version__",
    # Database aliases (MCP parity with ``dataset_db_*`` tools)
    "db_build",
    "db_search",
    "db_show_stats",
    # Search + filter (MCP parity with ``filter_results`` /
    # ``list_sources``)
    "filter_results",
    "list_sources",
    # Per-source ``<src>_fetch`` aliases (MCP parity with
    # ``dataset_<src>_fetch`` tools)
    "openneuro_fetch",
    "dandi_fetch",
    "physionet_fetch",
    "gin_fetch",
    "gin_search",
    "gin_info",
    "gin_download",
    "zenodo_fetch",
    "figshare_fetch",
    "openml_fetch",
    "moleculenet_fetch",
    "geo_fetch",
    "chembl_fetch",
    "clinicaltrials_fetch",
    # HuggingFace family
    "huggingface_fetch",
    "huggingface_search",
    "huggingface_info",
    "huggingface_download_file",
    # Unified dispatcher (issue #36)
    "download_dataset",
    # Agentic AI-for-science benchmark cohorts (MCP parity with
    # ``dataset_<bench>_standardize`` tools)
    "corebench_standardize",
    "bixbench_standardize",
    "biomysterybench_standardize",
    # Checksum-verified single-file fetch with a provenance record, and
    # the registry of well-known reference files (MCP parity with
    # ``dataset_fetch_file`` / ``dataset_fetch_reference`` /
    # ``dataset_list_references``)
    "fetch_file",
    # Signed definition (dataset.json) of a folder of data
    "DefinitionCheck",
    "create_dataset_definition",
    "read_dataset_definition",
    "sign_dataset_definition",
    "check_dataset_definition",
    "lock_dataset",
    "create_file_manifest",
    "validate_file_manifest",
    "replay_file_manifest",
    "fetch_reference",
    "list_references",
    # The v1 API operations (REST /api/v1/dataset/, MCP dataset_*_*)
    "datasets_list",
    "datasets_get",
    "cache_entries_get",
    "project_datasets_list",
    "project_datasets_create",
    "project_datasets_fetch",
    "jobs_get",
    "curated_datasets_list",
    "curated_datasets_get",
]

# EOF
