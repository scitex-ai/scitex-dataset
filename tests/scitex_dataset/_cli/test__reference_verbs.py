#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# File: tests/scitex_dataset/_cli/test__reference_verbs.py

"""Mirror test for ``src/scitex_dataset/_cli/_reference_verbs.py``.

``general reference list|fetch`` driven through click's CliRunner; ``fetch``
pulls from the REAL loopback HTTP server (``tests/conftest.py``). No mocks.
"""

from __future__ import annotations

import json
from contextlib import contextmanager
from datetime import datetime, timezone
from hashlib import sha256
from pathlib import Path

import pytest

from scitex_dataset._cli import main
from scitex_dataset.general import reference as _ref


@contextmanager
def _registered(key, entry):
    saved = dict(_ref.REFERENCES)
    _ref.REFERENCES[key] = entry
    try:
        yield
    finally:
        _ref.REFERENCES.clear()
        _ref.REFERENCES.update(saved)


@pytest.fixture
def loopback_entry(loopback_server, loopback_payload_sha256):
    base, _ = loopback_server
    entry = {  # stx-allow: STX-SAC001 (reason: Dataset registry entries require name and download URL.)
        "name": "Loopback payload",
        "url": f"{base}/payload.bin",
        "filename": "payload.bin",
        "sha256": loopback_payload_sha256,
        "size_bytes": 0,
        "license": "CC0-1.0",
        "citation": "Loopback, T. (2026).",
    }
    with _registered("loopback", entry):
        yield entry


def _json_output(result):
    if result.exit_code:
        pytest.fail(f"Command exited with {result.exit_code}: {result.exception}")
    return json.loads(result.output)  # stx-allow: STX-IO006 (reason: CLI stdout)


def test_reference_list_json_includes_mnist(cli_runner):
    # Arrange
    args = ["general", "reference", "list", "--json"]
    # Act
    result = cli_runner.invoke(main, args)
    # Assert
    assert "mnist" in [e["id"] for e in _json_output(result)]


def test_reference_list_human_output_names_mnist(cli_runner):
    # Arrange
    args = ["general", "reference", "list"]
    # Act
    result = cli_runner.invoke(main, args)
    # Assert
    assert "mnist" in result.output


def test_reference_list_human_output_covers_every_entry(cli_runner):
    # Arrange
    args = ["general", "reference", "list"]
    entries = _ref.list_references()
    count = sum(len(_ref.reference_files(entry)) for entry in entries)
    # Act
    result = cli_runner.invoke(main, args)
    # Assert
    assert result.output.splitlines()[-1] == f"{len(entries)} references, {count} files"


def _fetch_json_args(name, dest):
    return ["general", "reference", "fetch", name, "--dest", str(dest), "--json"]


def test_reference_fetch_json_emits_verified_record(
    cli_runner, tmp_path, loopback_entry
):
    # Arrange
    args = _fetch_json_args("loopback", tmp_path)
    # Act
    result = cli_runner.invoke(main, args)
    # Assert
    assert _json_output(result)["sha256"] == loopback_entry["sha256"]


def test_reference_fetch_json_distinguishes_download_and_verification(
    cli_runner, tmp_path, loopback_entry, loopback_server
):
    # Arrange
    args = _fetch_json_args("loopback", tmp_path)
    _, hits = loopback_server
    # Act
    first = _json_output(cli_runner.invoke(main, args))
    second = _json_output(cli_runner.invoke(main, args))
    # Assert
    # Calls within one second can have identical timestamps.
    assert (
        first["cached"] is False,
        second["cached"] is True,
        hits["payload.bin"],
    ) == (True, True, 1)


def test_reference_fetch_json_includes_utc_time_for_both_calls(
    cli_runner, tmp_path, loopback_entry
):
    # Arrange
    args = _fetch_json_args("loopback", tmp_path)
    # Act
    records = [_json_output(cli_runner.invoke(main, args)) for _ in range(2)]
    times = [datetime.fromisoformat(record["retrieved_at"]) for record in records]
    # Assert
    assert [stamp.tzinfo for stamp in times] == [timezone.utc, timezone.utc]


@pytest.mark.parametrize("cached_index", [0, 1])
def test_reference_fetch_json_reports_cache_per_file(
    cli_runner, tmp_path, loopback_server, loopback_payload, cached_index
):
    # Arrange
    base, hits = loopback_server
    local = b"already verified locally"
    (tmp_path / "local.bin").write_bytes(local)
    files = [
        {
            "path": "payload.bin",
            "url": f"{base}/payload.bin",
            "sha256": sha256(loopback_payload).hexdigest(),
            "size_bytes": len(loopback_payload),
        }
    ]
    files.insert(
        cached_index,
        {
            "path": "local.bin",
            "url": f"{base}/local.bin",
            "sha256": sha256(local).hexdigest(),
            "size_bytes": len(local),
        },
    )
    entry = {"name": "Mixed files", "files": files}
    args = _fetch_json_args("mixed", tmp_path)
    # Act
    with _registered("mixed", entry):
        result = cli_runner.invoke(main, args)
    records = _json_output(result)
    # Assert
    assert ([(Path(r["path"]).name, r["cached"]) for r in records], hits) == (
        [(item["path"], i == cached_index) for i, item in enumerate(files)],
        {"payload.bin": 1},
    )


def test_reference_fetch_second_run_reports_cached(
    cli_runner, tmp_path, loopback_entry
):
    # Arrange
    args = ["general", "reference", "fetch", "loopback", "--dest", str(tmp_path)]
    cli_runner.invoke(main, args)
    # Act
    result = cli_runner.invoke(main, args)
    # Assert
    assert "cached (verified)" in result.output


def test_reference_fetch_wrong_existing_file_exits_nonzero(
    cli_runner, tmp_path, loopback_entry
):
    # Arrange
    (tmp_path / "payload.bin").write_bytes(b"not the payload")
    args = ["general", "reference", "fetch", "loopback", "--dest", str(tmp_path)]
    # Act
    result = cli_runner.invoke(main, args)
    # Assert
    assert result.exit_code == 1


def test_reference_fetch_unknown_name_exits_nonzero(cli_runner, tmp_path):
    # Arrange
    args = ["general", "reference", "fetch", "nope", "--dest", str(tmp_path)]
    # Act
    result = cli_runner.invoke(main, args)
    # Assert
    assert result.exit_code == 1


# EOF
