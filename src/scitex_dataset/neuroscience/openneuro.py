#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# Timestamp: "2026-01-29 22:35:00 (ywatanabe)"
# File: /home/ywatanabe/proj/scitex-dataset/src/scitex_dataset/neuroscience/openneuro.py

"""
OpenNeuro dataset fetcher using GraphQL API.

Example:
    >>> from scitex_dataset import fetch_all_datasets, format_dataset
    >>> datasets = fetch_all_datasets(max_datasets=10)
    >>> formatted = [format_dataset(ds) for ds in datasets]
"""

from __future__ import annotations

from typing import Optional

import httpx as _httpx  # noqa: N812
from httpx import HTTPError as _HTTPError
from scitex_dev.decorators import supports_return_as

from .._http import CatalogFetchError, flag_incomplete, send_with_retry

OPENNEURO_API = "https://openneuro.org/crn/graphql"

__all__ = [
    "OPENNEURO_API",
    "fetch_datasets",
    "fetch_all_datasets",
    "format_dataset",
]


def _make_query(first: int = 10, after: Optional[str] = None) -> str:
    after_arg = f', after: "{after}"' if after else ""
    return f"""
query {{
  datasets(first: {first}{after_arg}) {{
    edges {{
      node {{
        id
        name
        created
        public
        publishDate
        analytics {{ views downloads }}
        draft {{
          modified
          readme
          description {{
            Name BIDSVersion License Authors SeniorAuthor
            DatasetDOI DatasetType Acknowledgements
            HowToAcknowledge Funding ReferencesAndLinks EthicsApprovals
          }}
          summary {{
            modalities primaryModality secondaryModalities
            sessions subjects tasks size totalFiles dataProcessed
          }}
        }}
      }}
    }}
    pageInfo {{ hasNextPage endCursor }}
  }}
}}
"""


@supports_return_as
def fetch_datasets(first: int = 10, after: Optional[str] = None) -> dict:
    """Fetch a single page of datasets from OpenNeuro."""
    response = send_with_retry(
        lambda: _httpx.post(
            OPENNEURO_API,
            json={"query": _make_query(first, after)},
            headers={"Content-Type": "application/json"},
            timeout=60.0,
            follow_redirects=True,
        ),
        source="openneuro",
    )
    return response.json()


@supports_return_as
def fetch_all_datasets(
    batch_size: int = 100,
    max_datasets: Optional[int] = None,
    logger=None,
) -> list[dict]:
    """Fetch every dataset record from OpenNeuro by paginating GraphQL.

    Walks the public ``crn/graphql`` endpoint with cursor-based
    pagination until exhausted (or ``max_datasets`` is reached). Use
    ``format_dataset`` to project each raw record into the package's
    common dataset schema.

    Parameters
    ----------
    batch_size : int, default 100
        Records per HTTP request. The OpenNeuro server caps this; the
        function does not validate the upper bound.
    max_datasets : int, optional
        Stop after this many records. ``None`` (default) fetches the
        entire catalog.
    logger : logging.Logger, optional
        If provided, progress and server errors are logged.

    Returns
    -------
    CatalogRecords
        Raw GraphQL ``node`` dicts, in catalog order (a ``list``). Pass each
        through ``format_dataset`` for the normalized schema.

        OpenNeuro answers some pages with a *partial* GraphQL result: for a
        broken dataset the ``draft`` (or the whole node) comes back as
        ``null`` with an ``errors`` entry (e.g. "Unexpected end of JSON
        input"), while the rest of the page is intact. The walk keeps the
        page's records (dropping only ``null`` nodes) and goes on, and the
        result is flagged: ``.complete`` is False, ``.errors`` lists the
        server's messages, and an ``IncompleteCatalogWarning`` is emitted.
        (The walk used to stop at the first such page, which cut the
        1,969-dataset catalog to 1,100 without saying so.)

    Raises
    ------
    CatalogFetchError
        A page failed outright (HTTP error after retries, or a GraphQL
        answer with no data). Records read before it are on ``.partial``.

    Examples
    --------
    >>> records = fetch_all_datasets(max_datasets=10)
    >>> len(records) <= 10
    True
    """
    all_datasets: list = []
    skipped: list = []
    cursor = None

    while True:
        try:
            result = fetch_datasets(first=batch_size, after=cursor)
        except (CatalogFetchError, _HTTPError) as exc:
            raise CatalogFetchError(
                "openneuro",
                f"page after cursor {cursor!r} failed: {exc}",
                partial=all_datasets,
            ) from exc

        datasets = (result.get("data") or {}).get("datasets")
        if datasets is None:
            raise CatalogFetchError(
                "openneuro",
                f"GraphQL answered without data: {result.get('errors')}",
                partial=all_datasets,
            )
        edges = datasets.get("edges") or []
        page_info = datasets.get("pageInfo") or {}

        for edge in edges:
            node = (edge or {}).get("node")
            if node is not None:
                all_datasets.append(node)
        for error in result.get("errors") or []:
            skipped.append(
                error.get("message", str(error)) if isinstance(error, dict) else error
            )

        if logger:
            logger.info(f"Fetched {len(all_datasets)} datasets...")

        if max_datasets and len(all_datasets) >= max_datasets:
            all_datasets = all_datasets[:max_datasets]
            break

        if not page_info.get("hasNextPage"):
            break

        cursor = page_info.get("endCursor")

    return flag_incomplete("openneuro", all_datasets, skipped, logger=logger)


def _modalities(summary: dict) -> list[str]:
    """Every modality OpenNeuro lists for a dataset, lower-cased, deduplicated.

    The union of ``modalities``, ``primaryModality`` and
    ``secondaryModalities``, so ``"eeg" in record["modalities"]`` is the one
    test a caller needs (eeg, ieeg, meg, mri, pet, nirs, beh, motion, ...).
    """
    values = [
        *(summary.get("modalities") or []),
        summary.get("primaryModality"),
        *(summary.get("secondaryModalities") or []),
    ]
    found: list[str] = []
    for value in values:
        if isinstance(value, str) and value.strip():
            lowered = value.strip().lower()
            if lowered not in found:
                found.append(lowered)
    return found


@supports_return_as
def format_dataset(node: dict) -> dict:
    """Project a raw OpenNeuro GraphQL node into the common dataset schema.

    Every catalog source exposes ``format_dataset`` returning the same
    shape so they can plug into ``database.build`` and
    ``search.search_datasets`` uniformly.

    Parameters
    ----------
    node : dict
        A single ``edges[].node`` element from the OpenNeuro GraphQL
        response (the ``draft`` / ``analytics`` keys are read; missing
        fields fall back to ``None`` / 0).

    Returns
    -------
    dict
        Normalized record with keys: ``id, name, n_subjects,
        modalities, tasks, size_gb, downloads, views, readme,
        license, doi, url, source``.
    """
    draft = node.get("draft") or {}
    description = draft.get("description") or {}
    summary = draft.get("summary") or {}
    analytics = node.get("analytics") or {}

    size_bytes = summary.get("size") or 0
    size_gb = size_bytes / (1024**3)  # stx-allow: STX-NL001
    primary = summary.get("primaryModality")

    return {
        "id": node["id"],
        "name": node.get("name") or description.get("Name", "N/A"),
        "created": node.get("created"),
        "modified": draft.get("modified"),
        "publish_date": node.get("publishDate"),
        "public": node.get("public"),
        "views": analytics.get("views"),
        "downloads": analytics.get("downloads"),
        "readme": draft.get("readme"),
        "bids_version": description.get("BIDSVersion"),
        "license": description.get("License"),
        "authors": description.get("Authors"),
        "senior_author": description.get("SeniorAuthor"),
        "doi": description.get("DatasetDOI"),
        "dataset_type": description.get("DatasetType"),
        "acknowledgements": description.get("Acknowledgements"),
        "how_to_acknowledge": description.get("HowToAcknowledge"),
        "funding": description.get("Funding"),
        "references_and_links": description.get("ReferencesAndLinks"),
        "ethics_approvals": description.get("EthicsApprovals"),
        # Lower-cased union of every modality field, for filtering:
        # ``"eeg" in record["modalities"]``.
        "modalities": _modalities(summary),
        "primary_modality": primary.lower() if isinstance(primary, str) else primary,
        "secondary_modalities": summary.get("secondaryModalities", []),
        "sessions": summary.get("sessions", []),
        "n_subjects": len(summary.get("subjects") or []),
        "tasks": summary.get("tasks", []),
        "size_gb": round(size_gb, 2),
        "total_files": summary.get("totalFiles", 0),
        "data_processed": summary.get("dataProcessed"),
    }


def _log_dataset(dataset: dict, logger) -> None:
    """Log formatted dataset information (internal use)."""
    logger.info(f"ID: {dataset['id']}")
    logger.info(f"  Name: {dataset['name']}")
    logger.info(f"  Modalities: {dataset['modalities']}")
    logger.info(f"  Subjects: {dataset['n_subjects']}")
    logger.info(f"  Size: {dataset['size_gb']:.2f} GB")


# EOF
