"""Exercise the installed Hub client against a small local snapshot."""

import subprocess
import sys
import tempfile
from pathlib import Path

import pytest

from scitex_dataset import FetchError
from scitex_dataset.cache import _stage_snapshot
from scitex_dataset.project._fetch import _link_into_project


@pytest.mark.parametrize(
    ("call", "relative"),
    [
        ("download_dataset('hf', 'demo/sample', 'cache')", "."),
        ("download_dataset('huggingface', 'demo/sample', 'cache')", "."),
        ("huggingface_download_file('demo/sample', 'data.csv', 'cache')", "data.csv"),
    ],
)
def test_download_returns_cached_hub_path(tmp_path, call, relative):
    # Arrange
    revision = "a" * 40
    repo = tmp_path / "cache/datasets--demo--sample"
    snapshot = repo / "snapshots" / revision
    snapshot.mkdir(parents=True)
    (snapshot / "data.csv").write_text("value\n42\n")
    (repo / "refs").mkdir()
    (repo / "refs/main").write_text(revision)
    # The Hub reads its offline flag at import time.
    env = {
        "HF_HUB_OFFLINE": "1",
        "PYTHONWARNINGS": "error:The `resume_download` argument:UserWarning",
        "HOME": str(tmp_path),
        "PYTHONPATH": str(Path(__file__).resolve().parents[2] / "src"),
        "PYTHONDONTWRITEBYTECODE": "1",
    }
    # Act
    result = subprocess.run(
        [sys.executable, "-c", f"import scitex_dataset as sd; print(sd.{call})"],
        env=env,
        cwd=tmp_path,
        check=True,
        capture_output=True,
        text=True,
    )
    # Assert
    assert Path(result.stdout.strip()) == snapshot / relative


def test_project_gets_only_selected_snapshot_files(tmp_path):
    # Arrange
    files = tmp_path / "files"
    files.mkdir()
    with tempfile.TemporaryDirectory(dir=tmp_path) as staging:
        repo = Path(staging) / "datasets--demo--sample"
        snapshot = repo / "snapshots" / ("a" * 40)
        (snapshot / "tables").mkdir(parents=True)
        (repo / "refs").mkdir()
        (repo / "refs/main").write_text(snapshot.name)
        (repo / "blobs").mkdir()
        (repo / "blobs/value").write_bytes(b"value\n42\n")
        (snapshot / "tables/data.csv").symlink_to("../../../blobs/value")
        # Act
        items = _stage_snapshot(Path(staging), snapshot, files, lambda *_: None)
    _link_into_project(tmp_path, {"files": items}, files, "project")
    output = tmp_path / "project/tables/data.csv"
    # Assert
    assert ([(i["path"], i["size_bytes"]) for i in items], output.read_bytes()) == (
        [("tables/data.csv", 9)],
        b"value\n42\n",
    )


def _stage_project(root, folders):
    files = root / "files"
    staging = root / "staging"
    snapshot = staging / "snapshot"
    staging.mkdir()
    blob = staging / "blob"
    blob.write_bytes(b"original")
    for folder in folders:
        (snapshot / folder).mkdir(parents=True)
        (snapshot / folder / "x.csv").symlink_to(blob)
    items = _stage_snapshot(staging, snapshot, files, lambda *_: None)
    _link_into_project(root, {"files": items}, files, "project")
    return files


def test_edit_leaves_identical_sibling_unchanged(tmp_path):
    # Arrange
    _stage_project(tmp_path, ["a", "b"])
    # Act
    (tmp_path / "project/a/x.csv").write_bytes(b"edited")
    # Assert
    assert (tmp_path / "project/b/x.csv").read_bytes() == b"original"


def test_retry_restores_cache_and_keeps_project_edit(tmp_path):
    # Arrange
    files = _stage_project(tmp_path, ["a"])
    edited = tmp_path / "project/a/x.csv"
    edited.write_bytes(b"longer project edit")
    retry = tmp_path / "retry"
    snapshot = retry / "snapshot"
    (snapshot / "a").mkdir(parents=True)
    (snapshot / "a/x.csv").write_bytes(b"original")
    # Act
    _stage_snapshot(retry, snapshot, files, lambda *_: None)
    # Assert
    assert ((files / "a/x.csv").read_bytes(), edited.read_bytes()) == (
        b"original",
        b"longer project edit",
    )


@pytest.mark.parametrize("new_path", ["a", "a/x.csv/part", "replacement.csv"])
def test_revision_replaces_complete_tree(tmp_path, new_path):
    # Arrange
    files = _stage_project(tmp_path, ["a", "retired"])
    retry = tmp_path / "retry"
    snapshot = retry / "snapshot"
    target = snapshot / new_path
    target.parent.mkdir(parents=True)
    target.write_bytes(b"new")
    # Act
    _stage_snapshot(retry, snapshot, files, lambda *_: None)
    current = {
        p.relative_to(files).as_posix(): p.read_bytes()
        for p in files.rglob("*")
        if p.is_file()
    }
    # Assert
    assert (current, (tmp_path / "project/retired/x.csv").read_bytes()) == (
        {new_path: b"new"},
        b"original",
    )


def test_empty_snapshot_is_rejected(tmp_path):
    # Arrange
    snapshot = tmp_path / "snapshot"
    snapshot.mkdir()
    # Act
    # Assert
    with pytest.raises(FetchError, match="empty"):
        _stage_snapshot(tmp_path, snapshot, tmp_path / "files", lambda *_: None)
