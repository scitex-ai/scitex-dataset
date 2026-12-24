#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# File: /home/ywatanabe/proj/scitex-dataset/tests/scitex_dataset/general/test_openml.py

"""Tests for the OpenML catalog fetcher.

No mocks: redirect and failure handling run real HTTP against a loopback
server answering from a scripted queue.

Regression: ``www.openml.org`` started answering every API call with
``301 Moved Permanently`` to ``openml.org``; httpx does not follow
redirects by default, so ``openml_fetch`` raised ``HTTPStatusError`` on the
first page.
"""

from __future__ import annotations

from contextlib import contextmanager
from typing import Iterator

import scitex_dataset.general.openml as _om_mod
from scitex_dataset.general.openml import OPENML_API, format_dataset
from tests._scripted_http import scripted_server


@contextmanager
def _api_at(url: str) -> Iterator[None]:
    saved = _om_mod.OPENML_API
    _om_mod.OPENML_API = url
    try:
        yield
    finally:
        _om_mod.OPENML_API = saved


def _walk(replies, page_size=100):
    """fetch_all_datasets against a scripted server; (result|exception, srv)."""
    with scripted_server(replies) as srv:
        with _api_at(srv["url"] + "/api/v1/json"):
            try:
                outcome = _om_mod.fetch_all_datasets(page_size=page_size)
            except Exception as exc:  # noqa: BLE001 - the exception is the result
                outcome = exc
    return outcome, srv


_LISTING = {"data": {"dataset": [{"did": 2, "name": "anneal", "version": 1}]}}
_END = (412, {}, {"error": {"code": "372", "message": "No results"}})


def _page(*dids):
    return (200, {}, {"data": {"dataset": [{"did": d, "name": f"d{d}"} for d in dids]}})


def test_fetch_all_datasets_pages_with_path_segments_not_query_params():
    # Arrange: openml.org ignores ?offset=&limit= and returns the whole list
    expected = "/api/v1/json/data/list/limit/100/offset/0/status/active"
    # Act
    _outcome, srv = _walk([(200, {}, _LISTING)])
    # Assert
    assert srv["paths"][0] == expected


def test_fetch_all_datasets_advances_the_offset_until_412():
    # Arrange
    replies = [_page(1, 2), _page(3, 4), _END]
    # Act
    outcome, _srv = _walk(replies, page_size=2)
    # Assert
    assert [r["did"] for r in outcome] == [1, 2, 3, 4]


def test_fetch_all_datasets_raises_when_the_server_ignores_the_limit():
    # Arrange: the 2026-12-03 failure - every page is the whole list
    from scitex_dataset import CatalogFetchError

    replies = [_page(1, 2, 3)] * 3
    # Act
    outcome, _srv = _walk(replies, page_size=2)
    # Assert
    assert isinstance(outcome, CatalogFetchError)


def test_openml_api_uses_the_canonical_host_without_www():
    # Arrange
    canonical = "https://openml.org/api/v1/json"
    # Act
    actual = OPENML_API
    # Assert
    assert actual == canonical


def test_fetch_all_datasets_follows_a_301_redirect():
    # Arrange
    moved = (301, {"Location": "/moved/api/v1/json/data/list"}, {})
    replies = [moved, (200, {}, _LISTING)]
    # Act
    outcome, _srv = _walk(replies)
    # Assert
    assert [r["name"] for r in outcome] == ["anneal"]


def test_fetch_all_datasets_treats_412_as_the_end_of_the_list():
    # Arrange
    replies = [(412, {}, {"error": {"code": "372", "message": "No results"}})]
    # Act
    outcome, _srv = _walk(replies)
    # Assert
    assert outcome == []


def test_fetch_all_datasets_raises_catalog_fetch_error_on_persistent_503():
    # Arrange
    from scitex_dataset import CatalogFetchError

    replies = [(503, {"Retry-After": "0"}, {})] * 10
    # Act
    outcome, _srv = _walk(replies)
    # Assert
    assert isinstance(outcome, CatalogFetchError)


def test_format_dataset_url_points_at_the_canonical_host():
    # Arrange
    record = {"did": 61, "name": "iris"}
    # Act
    formatted = format_dataset(record)
    # Assert
    assert formatted["url"] == "https://openml.org/d/61"


# EOF
