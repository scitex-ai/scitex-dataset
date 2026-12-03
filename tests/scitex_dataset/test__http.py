#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# File: /home/ywatanabe/proj/scitex-dataset/tests/scitex_dataset/test__http.py

"""Tests for the polite, failure-loud catalog HTTP helper.

No mocks: every request goes to a real HTTP server on 127.0.0.1 that
answers from a scripted queue of (status, headers, body) replies. Waits are
recorded by passing a ``sleep`` callable, so the tests assert the exact
backoff without spending it.
"""

from __future__ import annotations

import warnings

import httpx

from scitex_dataset._http import (
    CatalogFetchError,
    CatalogRecords,
    IncompleteCatalogWarning,
    flag_incomplete,
    send_with_retry,
)
from tests._scripted_http import scripted_server as _scripted_server


def test_send_with_retry_honours_retry_after_then_succeeds():
    # Arrange
    replies = [
        (429, {"Retry-After": "7"}, {}),
        (200, {}, {"ok": True}),
    ]
    waits: list[float] = []
    # Act
    with _scripted_server(replies) as srv:
        response = send_with_retry(
            lambda: httpx.get(f"{srv['url']}/list", timeout=5),
            source="test",
            sleep=waits.append,
        )
    # Assert
    assert (response.json(), waits) == ({"ok": True}, [7.0])


def test_send_with_retry_backs_off_exponentially_without_retry_after():
    # Arrange
    replies = [(503, {}, {}), (503, {}, {}), (200, {}, {"ok": True})]
    waits: list[float] = []
    # Act
    with _scripted_server(replies) as srv:
        send_with_retry(
            lambda: httpx.get(srv["url"], timeout=5),
            source="test",
            base_delay=1.0,
            sleep=waits.append,
        )
    # Assert
    assert waits == [1.0, 2.0]


def test_send_with_retry_caps_a_huge_retry_after():
    # Arrange
    replies = [(429, {"Retry-After": "86400"}, {}), (200, {}, {})]
    waits: list[float] = []
    # Act
    with _scripted_server(replies) as srv:
        send_with_retry(
            lambda: httpx.get(srv["url"], timeout=5),
            source="test",
            max_delay=30.0,
            sleep=waits.append,
        )
    # Assert
    assert waits == [30.0]


def _failure(replies, **kwargs):
    """Run send_with_retry against ``replies``; return (exception, hits)."""
    with _scripted_server(replies) as srv:
        try:
            send_with_retry(
                lambda: httpx.get(srv["url"], timeout=5),
                sleep=lambda _s: None,
                **kwargs,
            )
        except Exception as exc:  # noqa: BLE001 - the exception is the result
            return exc, srv["hits"]
    return None, srv["hits"]


def test_send_with_retry_raises_catalog_fetch_error_when_retries_exhausted():
    # Arrange
    replies = [(429, {"Retry-After": "0"}, {})] * 3
    # Act
    exc, _hits = _failure(replies, source="zenodo", max_retries=2)
    # Assert
    assert isinstance(exc, CatalogFetchError) and "gave up after 2 retries" in str(exc)


def test_send_with_retry_stops_after_max_retries_plus_one_attempts():
    # Arrange
    replies = [(429, {"Retry-After": "0"}, {})] * 5
    # Act
    _exc, hits = _failure(replies, source="test", max_retries=2)
    # Assert
    assert hits == 3


def test_send_with_retry_raises_http_status_error_for_a_404():
    # Arrange
    replies = [(404, {}, {}), (200, {}, {})]
    # Act
    exc, _hits = _failure(replies, source="test")
    # Assert
    assert isinstance(exc, httpx.HTTPStatusError)


def test_send_with_retry_does_not_retry_a_404():
    # Arrange
    replies = [(404, {}, {}), (200, {}, {})]
    # Act
    _exc, hits = _failure(replies, source="test")
    # Assert
    assert hits == 1


def test_send_with_retry_paces_consecutive_requests_to_one_source():
    # Arrange
    replies = [(200, {}, {}), (200, {}, {})]
    waits: list[float] = []
    # Act
    with _scripted_server(replies) as srv:
        for _ in range(2):
            send_with_retry(
                lambda: httpx.get(srv["url"], timeout=5),
                source="pace-test",
                min_interval=60.0,
                sleep=waits.append,
            )
    # Assert
    assert len(waits) == 1 and 0 < waits[0] <= 60.0


def test_catalog_fetch_error_carries_partial_records_and_says_so():
    # Arrange
    partial = [{"id": 1}] * 750
    # Act
    exc = CatalogFetchError("zenodo", "page 31 failed", partial=partial)
    # Assert
    assert (len(exc.partial), "750 records" in str(exc)) == (750, True)


def test_flag_incomplete_marks_result_and_warns():
    # Arrange
    records, errors = [{"id": "ds1"}], ["broken ds2"]
    # Act
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        result = flag_incomplete("openneuro", records, errors)
    # Assert
    assert (
        isinstance(result, CatalogRecords),
        result.complete,
        result.errors,
        [w.category for w in caught],
    ) == (True, False, ["broken ds2"], [IncompleteCatalogWarning])


def test_flag_incomplete_without_errors_is_complete_and_silent():
    # Arrange
    records = [{"id": "ds1"}]
    # Act
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        result = flag_incomplete("openneuro", records, [])
    # Assert
    assert (result.complete, list(result), caught) == (True, [{"id": "ds1"}], [])


# EOF
