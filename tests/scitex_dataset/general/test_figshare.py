"""Tests for the Figshare client against a real local HTTP server."""

import pytest
from tests._scripted_http import scripted_server

from scitex_dataset import CatalogFetchError
from scitex_dataset.general import figshare


def _fetch_from(url, **kwargs):
    original = figshare.FIGSHARE_API
    figshare.FIGSHARE_API = url
    try:
        return figshare.fetch_all_datasets(**kwargs)
    finally:
        figshare.FIGSHARE_API = original


def test_refusal_is_reported_as_a_catalog_error():
    # Arrange
    replies = [(403, {}, {})]
    # Act
    with scripted_server(replies) as server:
        # Assert
        with pytest.raises(CatalogFetchError, match="HTTP 403"):
            _fetch_from(server["url"], query="biology")


def test_fetch_all_datasets_returns_at_most_max_datasets():
    # Arrange
    replies = [(200, {}, [{"id": i} for i in range(25)])]
    # Act
    with scripted_server(replies) as server:
        records = _fetch_from(server["url"], max_datasets=3)
    # Assert
    assert [r["id"] for r in records] == [0, 1, 2]
