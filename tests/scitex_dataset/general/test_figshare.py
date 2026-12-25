"""Tests for the Figshare client against a real local HTTP server."""

import re

import pytest
from tests._local_https import run_local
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


def test_detail_rate_limit_is_reported(tmp_path):
    # Arrange
    replies = [(429, {"Retry-After": "0"}, {"message": "busy"})] * 6
    code = """
from scitex_dataset._http import CatalogFetchError
from scitex_dataset.general.figshare import format_dataset
try:
    print(format_dataset({"id": 42, "doi": "10.1/item", "published_date": "2020"}))
except CatalogFetchError as exc:
    print(exc.source)
"""
    # Act
    result = run_local(tmp_path, "api.figshare.com", replies, code)
    # Assert
    assert result == ("figshare", 6)


def test_detail_retry_retains_listing_metadata(tmp_path):
    # Arrange
    replies = [(429, {"Retry-After": "0"}, {}), (200, {}, {"files": [{"size": 7}]})]
    code = """
from scitex_dataset.general.figshare import format_dataset
result = format_dataset({"id": 42, "doi": "10.1/item", "published_date": "2020"})
print(result["doi"], result["publish_date"], result["size_bytes"])
"""
    # Act
    result = run_local(tmp_path, "api.figshare.com", replies, code)
    # Assert
    assert result == ("10.1/item 2020 7", 2)


def test_cli_reports_failed_article_details(tmp_path):
    # Arrange
    replies = [(200, {}, [{"id": 42}]), (404, {}, {})]
    code = """
from click.testing import CliRunner
from scitex_dataset._cli._factory import make_fetch_command
result = CliRunner().invoke(make_fetch_command("figshare"), ["-n", "1"])
print(result.exit_code, result.output)
"""
    # Act
    output, _ = run_local(tmp_path, "api.figshare.com", replies, code)
    # Assert
    assert re.match(r"1 .*Error: figshare:", output, re.DOTALL)
