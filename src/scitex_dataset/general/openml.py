#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
OpenML API client for machine learning dataset discovery.

OpenML is an open platform for sharing machine learning datasets,
tasks, and experiments. It hosts thousands of curated ML datasets.

API Documentation: https://www.openml.org/apis
"""

from typing import Optional

import httpx
from httpx import HTTPError as _HTTPError
from scitex_dev.decorators import supports_return_as

from .._http import CatalogFetchError, send_with_retry

#: The canonical host. ``www.openml.org`` now answers every API call with
#: ``301 Moved Permanently`` to ``openml.org``; redirects are followed too so
#: a future move does not break the walk again.
OPENML_API = "https://openml.org/api/v1/json"


@supports_return_as
def fetch_datasets(
    offset: int = 0,
    limit: int = 100,
    status: str = "active",
) -> dict:
    """
    Fetch datasets from OpenML.

    Parameters
    ----------
    offset : int
        Offset for pagination.
    limit : int
        Number of results per request (max 10000).
    status : str
        Dataset status filter: 'active', 'deactivated', 'all'.

    Returns
    -------
    dict
        API response with dataset list.
    """
    # OpenML's REST filters are PATH segments. As query parameters
    # (``?offset=&limit=``) they are ignored: every request returns the whole
    # active list (7,129 records on 2026-12-03), so offset paging never ended.
    url = f"{OPENML_API}/data/list/limit/{int(limit)}/offset/{int(offset)}/status/{status}"
    response = send_with_retry(
        lambda: httpx.get(url, timeout=60, follow_redirects=True),
        source="openml",
    )
    return response.json()


@supports_return_as
def fetch_all_datasets(
    max_datasets: Optional[int] = None,
    page_size: int = 100,
    logger=None,
) -> list[dict]:
    """
    Fetch all datasets from OpenML with pagination.

    Parameters
    ----------
    max_datasets : int, optional
        Maximum number of datasets to fetch.
    page_size : int
        Datasets per request.
    logger : optional
        Logger for progress messages.

    Returns
    -------
    list[dict]
        List of raw dataset dictionaries.

    Raises
    ------
    CatalogFetchError
        A page failed after bounded retries; records read before it are on
        the exception's ``.partial``.
    """
    all_datasets = []
    offset = 0

    while True:
        if logger:
            logger.info(f"Fetching OpenML offset {offset}...")

        try:
            data = fetch_datasets(offset=offset, limit=page_size)
        except _HTTPError as exc:
            response = getattr(exc, "response", None)
            if getattr(response, "status_code", None) == 412:
                # 412 = no results at this offset (the end of the list)
                break
            raise CatalogFetchError(
                "openml", f"offset {offset} failed: {exc}", partial=all_datasets
            ) from exc
        except CatalogFetchError as exc:
            raise CatalogFetchError(
                "openml", f"offset {offset} failed: {exc}", partial=all_datasets
            ) from exc

        datasets = data.get("data", {}).get("dataset", [])
        if not datasets:
            break
        if len(datasets) > page_size:
            # The server ignored the limit, so the offset cannot page it.
            # Fail rather than loop forever re-reading the same list.
            raise CatalogFetchError(
                "openml",
                f"asked for {page_size} records at offset {offset} and got"
                f" {len(datasets)}; the server is not paging",
                partial=all_datasets,
            )

        all_datasets.extend(datasets)

        if logger:
            logger.info(
                f"  Retrieved {len(datasets)} records (total: {len(all_datasets)})"
            )

        if max_datasets and len(all_datasets) >= max_datasets:
            all_datasets = all_datasets[:max_datasets]
            break

        if len(datasets) < page_size:
            break

        offset += page_size

    return all_datasets


@supports_return_as
def format_dataset(record: dict) -> dict:
    """
    Format an OpenML dataset into a standardized dataset dictionary.

    Parameters
    ----------
    record : dict
        Raw OpenML dataset from list API.

    Returns
    -------
    dict
        Standardized dataset dictionary.
    """
    did = record.get("did", "")
    name = record.get("name", "")
    n_instances = record.get("NumberOfInstances", 0)
    n_features = record.get("NumberOfFeatures", 0)
    n_classes = record.get("NumberOfClasses", 0)
    n_missing = record.get("NumberOfMissingValues", 0)

    # Qualities that OpenML provides
    qualities = record.get("quality", [])
    quality_dict = {}
    if isinstance(qualities, list):
        for q in qualities:
            if isinstance(q, dict):
                quality_dict[q.get("name", "")] = q.get("value", "")

    return {
        "id": str(did),
        "doi": "",
        "name": name,
        "description": "",
        "created": record.get("upload_date", ""),
        "modified": record.get("upload_date", ""),
        "version": str(record.get("version", "")),
        "authors": [],
        "keywords": [],
        "license": "",
        "n_instances": int(n_instances) if n_instances else 0,
        "n_features": int(n_features) if n_features else 0,
        "n_classes": int(n_classes) if n_classes else 0,
        "n_missing_values": int(n_missing) if n_missing else 0,
        "n_downloads": int(record.get("NumberOfDownloads", 0) or 0),
        "views": 0,
        "downloads": int(record.get("NumberOfDownloads", 0) or 0),
        "url": f"https://openml.org/d/{did}",
        "source": "openml",
    }


# EOF
