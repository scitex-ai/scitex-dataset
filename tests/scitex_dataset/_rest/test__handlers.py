#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# File: tests/scitex_dataset/_rest/test__handlers.py

"""The handlers through the SDK executor, as a local MCP caller (no web host)."""

from __future__ import annotations

import pytest

pytest.importorskip("scitex_sdk.app.api_mcp")

from scitex_sdk.app.api_exec import ApiCaller, execute  # noqa: E402
from scitex_sdk.app.api_mcp import call_tool, local_caller, tool_specs  # noqa: E402
from scitex_sdk.app.api_ops import operations  # noqa: E402

from scitex_dataset._rest import PLUGIN  # noqa: E402

OPS = {op.mcp_name: op for op in operations(PLUGIN)}
SPECS = {spec.name: spec for spec in tool_specs(PLUGIN)}


def test_search_finds_the_mnist_idx_reference():
    # Arrange
    arguments = {"q": "mnist idx", "repository": "reference"}
    # Act
    body = call_tool(SPECS["dataset_datasets_list"], arguments)
    # Assert
    assert [d["id"] for d in body["data"]] == ["reference:mnist-idx"]


def test_a_dataset_card_carries_its_licence():
    # Arrange
    arguments = {"dataset_id": "reference:mnist-idx"}
    # Act
    body = call_tool(SPECS["dataset_datasets_get"], arguments)
    # Assert
    assert body["data"]["license"].startswith("CC BY-SA 3.0")


def test_an_unknown_dataset_is_a_404_problem():
    # Arrange
    op = OPS["dataset_datasets_get"]
    # Act
    result = execute(op, local_caller(), {}, item_id="reference:nope")
    # Assert
    assert (result.status, result.body["code"]) == (404, "dataset.not_found")


def test_a_project_records_a_dataset_locally(tmp_path):
    # Arrange
    (tmp_path / "data").mkdir()
    arguments = {"project": str(tmp_path), "dataset": "reference:mnist-idx"}
    # Act
    body = call_tool(SPECS["dataset_project_datasets_create"], arguments)
    # Assert
    assert body["data"]["local_dir"] == "data/mnist-idx"


def test_a_read_only_caller_cannot_record(tmp_path):
    # Arrange
    op = OPS["dataset_project_datasets_create"]
    caller = ApiCaller(user=None, scopes=("dataset:*:read",), via="local")
    # Act
    result = execute(
        op, caller, {"project": str(tmp_path), "dataset": "reference:mnist-idx"}
    )
    # Assert
    assert result.body["code"] == "api.insufficient_scope"


def test_the_project_list_is_empty_for_a_new_project(tmp_path):
    # Arrange
    (tmp_path / "data").mkdir()
    # Act
    body = call_tool(SPECS["dataset_project_datasets_list"], {"project": str(tmp_path)})
    # Assert
    assert body["data"] == []


@pytest.fixture
def empty_dataset_root(tmp_path):
    """``SCITEX_DATASET_ROOT`` pointed at an empty directory, restored after."""
    import os

    previous = os.environ.get("SCITEX_DATASET_ROOT")
    os.environ["SCITEX_DATASET_ROOT"] = str(tmp_path)
    try:
        yield tmp_path
    finally:
        if previous is None:
            os.environ.pop("SCITEX_DATASET_ROOT", None)
        else:
            os.environ["SCITEX_DATASET_ROOT"] = previous


def test_a_curated_page_for_an_unprepared_benchmark_is_404(empty_dataset_root):
    # Arrange
    op = OPS["dataset_curated_datasets_get"]
    # Act
    result = execute(op, local_caller(), {}, item_id="corebench")
    # Assert
    assert result.status == 404


@pytest.fixture
def mixed_curated_root(empty_dataset_root, request):
    from scitex_dataset.ai_for_science import resolve_paths

    def prepare(name):
        folder = resolve_paths(name, dataset_root=empty_dataset_root).manifest_dir
        folder.mkdir(parents=True)
        manifest = folder / "MANIFEST.yaml"
        manifest.write_text(f"name: {name}\nfiles: []\n", encoding="utf-8")
        return manifest

    prepare("bixbench")
    manifest = prepare("corebench")
    if request.param == "malformed":
        manifest.write_text("missing colon\n", encoding="utf-8")
        yield "ValueError"
        return
    target = manifest.parent if request.param == "folder" else manifest
    mode = target.stat().st_mode
    try:
        target.chmod(0)
        try:
            manifest.read_bytes()
        except PermissionError:
            pass
        else:
            pytest.skip("Current user can read mode-zero files")
        yield "PermissionError"
    finally:
        target.chmod(mode)


@pytest.mark.parametrize(
    "mixed_curated_root", ["folder", "file", "malformed"], indirect=True
)
def test_curated_list_keeps_readable_datasets(mixed_curated_root, caplog):
    # Arrange
    op = OPS["dataset_curated_datasets_list"]
    # Act
    result = execute(op, local_caller(), {})
    warnings = [r.message for r in caplog.records if r.name == "scitex_dataset.curated"]
    # Assert
    assert (
        result.status,
        [row["id"] for row in result.body.get("data", [])],
        warnings,
    ) == (
        200,
        ["bixbench"],
        [f"Skipping curated dataset corebench ({mixed_curated_root})"],
    )


@pytest.mark.parametrize("mixed_curated_root", ["folder", "malformed"], indirect=True)
def test_unavailable_curated_detail_returns_404(mixed_curated_root):
    # Arrange
    op = OPS["dataset_curated_datasets_get"]
    # Act
    result = execute(op, local_caller(), {}, item_id="corebench")
    # Assert
    assert result.status == 404


def _curated_responses(dataset_root, text):
    from scitex_dataset.ai_for_science import resolve_paths

    folder = resolve_paths("corebench", dataset_root=dataset_root).manifest_dir
    folder.mkdir(parents=True)
    (folder / "MANIFEST.yaml").write_text(text, encoding="utf-8")
    detail = execute(
        OPS["dataset_curated_datasets_get"], local_caller(), {}, item_id="corebench"
    )
    listing = execute(OPS["dataset_curated_datasets_list"], local_caller(), {})
    return detail.status, listing.status, listing.body.get("data")


@pytest.mark.parametrize(
    "field,value",
    [
        pytest.param("size", 10**400, id="size-overflows-float"),
        ("size", 2**63),
        ("size", -1),
        ("size", True),
        ("size", "42"),
        ("size", float("inf")),
        ("path", 1),
        ("path", "../outside"),
        ("sha256", False),
        ("sha256", "z" * 64),
        ("extra", "unexpected"),
    ],
)
def test_invalid_file_entry_excludes_dataset(empty_dataset_root, field, value):
    # Arrange
    from scitex_dataset.ai_for_science._manifest import to_yaml

    entry = {"path": "inputs/a", "sha256": "a" * 64, "size": 1}
    entry[field] = value
    text = to_yaml({"name": "Example", "files": [entry]})
    # Act
    result = _curated_responses(empty_dataset_root, text)
    # Assert
    assert result == (404, 200, [])


@pytest.mark.parametrize(
    "field,value",
    [
        ("id", 1),
        ("name", False),
        ("version", 1.1),
        ("source_url", None),
        ("mask_seed", 123),
        ("prepared_at", float("nan")),
        ("scitex_dataset_version", 2),
        ("files", "invalid"),
    ],
)
def test_invalid_manifest_field_excludes_dataset(empty_dataset_root, field, value):
    # Arrange
    entry = {"path": "inputs/a", "sha256": "a" * 64, "size": 1}
    doc = {"name": "Example", "files": [entry]}
    doc[field] = value
    text = _manifest_text(doc)
    # Act
    result = _curated_responses(empty_dataset_root, text)
    # Assert
    assert result == (404, 200, [])


def _manifest_text(doc):
    from scitex_dataset.ai_for_science._manifest import to_yaml

    # The standard writer only accepts lists for files.
    if isinstance(doc["files"], str):
        return f"name: Example\nfiles: {doc['files']}\n"
    return to_yaml(doc)


# EOF
