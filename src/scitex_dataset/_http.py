#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# File: /home/ywatanabe/proj/scitex-dataset/src/scitex_dataset/_http.py

"""Polite, failure-loud HTTP for the catalog fetchers.

Every catalog walk is hundreds of requests against a public API that rate
limits anonymous clients. Three rules hold for every source that uses this:

1. **Pace.** Requests to one source are spaced by at least that source's
   ``min_interval`` seconds, so a long walk stays under the published limit
   instead of tripping it (Zenodo: 30 searches/minute anonymous).
2. **Retry what is transient, honouring the server.** 429 and 5xx answers,
   and transport errors, are retried with bounded exponential backoff; a
   ``Retry-After`` header, when present, sets the wait (capped).
3. **Fail loud.** When the retries are spent, :class:`CatalogFetchError`
   is raised. A walk that dies halfway raises it too, carrying the records
   fetched so far on ``.partial`` - a caller never receives a truncated
   catalog that looks complete.

A walk that finishes despite server errors on some records (records
dropped, or returned without some fields) returns a :class:`CatalogRecords` list with ``complete`` False and the
reasons on ``.errors``, and emits :class:`IncompleteCatalogWarning`.
"""

from __future__ import annotations

import email.utils
import threading
import time
import warnings
from typing import Callable, Optional

import httpx

__all__ = [
    "CatalogFetchError",
    "CatalogRecords",
    "IncompleteCatalogWarning",
    "RETRY_STATUSES",
    "send_with_retry",
]

#: Answers worth retrying: rate limited, or the server is briefly unwell.
RETRY_STATUSES = frozenset({429, 500, 502, 503, 504})

#: Defaults for every source; a fetcher may pass tighter ones.
DEFAULT_MAX_RETRIES = 5
DEFAULT_BASE_DELAY = 2.0
DEFAULT_MAX_DELAY = 120.0


class CatalogFetchError(RuntimeError):
    """A catalog could not be fetched in full.

    Attributes
    ----------
    source : str
        The catalog (``"zenodo"``, ``"physionet"``, ...).
    partial : list
        Records fetched before the failure. Empty when nothing was fetched.
        These are NOT the catalog; they are what was read before it broke.
    """

    def __init__(self, source: str, message: str, partial: Optional[list] = None):
        self.source = source
        self.partial = list(partial or [])
        suffix = (
            f" ({len(self.partial)} records fetched before the failure are on"
            " .partial; the catalog is incomplete)"
            if self.partial
            else ""
        )
        super().__init__(f"{source}: {message}{suffix}")


class IncompleteCatalogWarning(UserWarning):
    """A catalog walk finished, but the server failed on some records."""


class CatalogRecords(list):
    """The records of one catalog walk, flagged when it is not the whole catalog.

    A plain ``list`` to every existing caller. ``complete`` is False when the
    server failed to serve some records and ``errors`` says which and why.
    """

    def __init__(self, records=(), errors: Optional[list] = None):
        super().__init__(records)
        self.errors: list = list(errors or [])

    @property
    def complete(self) -> bool:
        return not self.errors


def flag_incomplete(source: str, records: list, errors: list, logger=None):
    """Wrap ``records`` as :class:`CatalogRecords` and warn when there are ``errors``."""
    result = CatalogRecords(records, errors)
    if errors:
        message = (
            f"{source}: catalog incomplete - {len(errors)} server error(s) during"
            f" the walk; the affected records are missing or lack fields."
            f" See .errors"
        )
        if logger:
            logger.warning(message)
        warnings.warn(message, IncompleteCatalogWarning, stacklevel=3)
    return result


# ---------------------------------------------------------------------------
# Pacing
# ---------------------------------------------------------------------------

_last_request: dict[str, float] = {}
_pace_lock = threading.Lock()


def _pace(source: str, min_interval: float, sleep: Callable[[float], None]) -> None:
    """Wait until ``min_interval`` seconds have passed since the last request."""
    if min_interval <= 0:
        return
    with _pace_lock:
        now = time.monotonic()
        wait = _last_request.get(source, -float("inf")) + min_interval - now
        if wait > 0:
            sleep(wait)
        _last_request[source] = time.monotonic()


def _retry_after_seconds(response) -> Optional[float]:
    """The server's ``Retry-After`` as seconds, or None when absent/unparseable."""
    headers = getattr(response, "headers", None) or {}
    value = headers.get("retry-after") or headers.get("Retry-After")
    if value is None:
        return None
    value = str(value).strip()
    try:
        return max(0.0, float(value))
    except ValueError:
        pass
    try:
        when = email.utils.parsedate_to_datetime(value)
    except (TypeError, ValueError):
        return None
    return max(0.0, when.timestamp() - time.time())


def send_with_retry(
    send: Callable[[], "httpx.Response"],
    *,
    source: str,
    min_interval: float = 0.0,
    max_retries: int = DEFAULT_MAX_RETRIES,
    base_delay: float = DEFAULT_BASE_DELAY,
    max_delay: float = DEFAULT_MAX_DELAY,
    sleep: Callable[[float], None] = time.sleep,
):
    """Send one request politely; retry transient failures; fail loud.

    Parameters
    ----------
    send : callable
        Zero-argument callable performing the request and returning the
        response (e.g. ``lambda: httpx.get(url, timeout=60)``).
    source : str
        Catalog name, for pacing and error messages.
    min_interval : float
        Minimum seconds between two requests to this source.
    max_retries : int
        Retries after the first attempt before giving up.
    base_delay, max_delay : float
        Exponential backoff ``base_delay * 2**attempt``, and the cap on any
        single wait (including a server's ``Retry-After``).
    sleep : callable
        The wait function (``time.sleep``).

    Returns
    -------
    httpx.Response
        A response whose status is not retryable. Non-retryable error
        statuses (4xx other than 429) are raised by ``raise_for_status``
        as :class:`httpx.HTTPStatusError`.

    Raises
    ------
    CatalogFetchError
        Retries exhausted on a 429/5xx answer or a transport error.
    """
    last_problem = ""
    for attempt in range(max_retries + 1):
        _pace(source, min_interval, sleep)
        backoff = min(max_delay, base_delay * (2**attempt))
        try:
            response = send()
        except httpx.TransportError as exc:
            last_problem = f"{type(exc).__name__}: {exc}"
            if attempt < max_retries:
                sleep(backoff)
                continue
            raise CatalogFetchError(
                source, f"gave up after {max_retries} retries ({last_problem})"
            ) from exc

        status = getattr(response, "status_code", 200)
        if status in RETRY_STATUSES:
            last_problem = f"HTTP {status} for {getattr(response, 'url', '')}"
            if attempt < max_retries:
                retry_after = _retry_after_seconds(response)
                wait = backoff if retry_after is None else retry_after
                sleep(min(max_delay, wait))
                continue
            raise CatalogFetchError(
                source, f"gave up after {max_retries} retries ({last_problem})"
            )

        response.raise_for_status()
        return response

    raise AssertionError("unreachable")  # pragma: no cover


# EOF
