"""Set SCITEX_DATASET_SPREADSHEETBENCH_ZIP to the local Verified ZIP.

Check the complete pinned release, including a temporary batch. This
test never downloads workbooks, evaluates formulas or runs a solver.
"""

import hashlib
import json
import os
import shutil
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile

import pytest

from scitex_dataset.ai_for_science._solver_project import (
    SolverProjectLeakError,
    assert_solver_project_clean,
    build_solver_project,
)
from scitex_dataset.ai_for_science._spreadsheetbench import CATEGORY_COUNTS, ROOT
from scitex_dataset.ai_for_science._spreadsheetbench_prepare import (
    ARCHIVE_SHA256,
    prepare,
    prepare_many,
)
from scitex_dataset.ai_for_science._validate import (
    read_public_task_contract,
    validate_submission,
)

ARCHIVE = os.environ.get("SCITEX_DATASET_SPREADSHEETBENCH_ZIP")
pytestmark = pytest.mark.skipif(
    not ARCHIVE, reason="No local SpreadsheetBench ZIP supplied"
)


def _digest(stream):
    digest = hashlib.sha256()
    for chunk in iter(lambda: stream.read(1024 * 1024), b""):
        digest.update(chunk)
    return digest.hexdigest()


def _read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def _check_project(solver, private, tmp, task_id):
    project = tmp / "project"
    doc = build_solver_project(
        solver, project, mapping=tmp / "mapping.json", eval_dir=private
    )
    assert doc["guard"]["clean"] and doc["ids"] == {"q1": task_id}
    shutil.copyfile(private / "reference.xlsx", project / "renamed.dat")
    with pytest.raises(SolverProjectLeakError) as caught:
        assert_solver_project_clean(
            project, eval_dir=private, task_ids=[task_id], native_id=doc["native_id"]
        )
    assert any(v["kind"] == "eval-copy" for v in caught.value.violations)


def _check_package(root, archive, category, item, friendly):
    import yaml
    from jsonschema import Draft7Validator

    solver = root / "for_solver" / friendly
    private = root / "eval"
    assert not any(p.is_symlink() for p in root.rglob("*"))
    assert {
        p.relative_to(solver).as_posix() for p in solver.rglob("*") if p.is_file()
    } == {
        "input/input.xlsx",
        "README.md",
        "task.jsonl",
        "submission.schema.json",
        "submission.example.json",
    }
    task_id = f"spreadsheetbench2-verified/{category}-{item['id']}"
    assert _read(solver / "task.jsonl") == {
        "task_id": task_id,
        "benchmark": "spreadsheetbench2-verified",
        "prompt": item["instruction"],
        "data": "./input",
    }
    answer = _read(private / "answers.jsonl")
    assert answer["task_id"] == task_id
    assert answer["answer"]["workbook"] == "reference.xlsx"
    assert answer["answer"]["answer_position"] == item["answer_position"]
    assert _read(private / "sources.jsonl")["sources"] == ["input.xlsx"]
    for path, field in [
        (solver / "input/input.xlsx", "spreadsheet_path"),
        (private / "reference.xlsx", "golden_response_path"),
    ]:
        with (
            path.open("rb") as staged,
            archive.open(f"{ROOT}/{category}/{item[field]}") as original,
        ):
            assert _digest(staged) == _digest(original)
    public = read_public_task_contract(solver)
    assert public["ok"] and public["task_ids"] == [task_id]
    example = _read(solver / "submission.example.json")
    Draft7Validator(_read(solver / "submission.schema.json")).validate(example)
    assert validate_submission(
        public["benchmark"], example, expected_task_ids=[task_id]
    )["ok"]
    manifest = root / ".scitex/dataset/MANIFEST.yaml"
    entries = yaml.safe_load(manifest.read_text(encoding="utf-8"))["files"]
    assert len(entries) == 10
    assert {f["path"] for f in entries} == {
        p.relative_to(root).as_posix()
        for p in root.rglob("*")
        if p.is_file() and p != manifest
    }
    for entry in entries:
        path = root / entry["path"]
        assert path.stat().st_size == entry["size"]
        with path.open("rb") as stream:
            assert _digest(stream) == entry["sha256"]
    with TemporaryDirectory(dir=root.parent) as tmp:
        _check_project(solver, private, Path(tmp), task_id)


def test_verified_archive_checksum():
    # Arrange
    path = Path(ARCHIVE)
    # Act
    with path.open("rb") as stream:
        digest = _digest(stream)
    # Assert
    assert digest == ARCHIVE_SHA256


@pytest.fixture
def verified_path():
    path = Path(ARCHIVE)
    with path.open("rb") as stream:
        if _digest(stream) != ARCHIVE_SHA256:
            pytest.fail("Unexpected release ZIP")
    yield path


def test_verified_archive_package_layout(tmp_path, verified_path):
    # Arrange
    path = verified_path
    with ZipFile(path) as archive:
        rows = sorted(
            (category, item["id"], item)
            for category in CATEGORY_COUNTS
            for item in json.loads(archive.read(f"{ROOT}/{category}/dataset.json"))
        )
        # Act
        batch = prepare_many(
            path,
            tmp_path / "batch",
            only=(f"{category}-{ident}" for category, ident, _ in rows),
        )
        # Assert
        assert len(list(batch.iterdir())) == len(rows) == 247
        for n, (category, ident, item) in enumerate(rows, 1):
            friendly = f"capsule-{n:03d}"
            _check_package(batch / friendly, archive, category, item, friendly)
            selector = friendly if n % 2 else f"{category}-{ident}"
            with TemporaryDirectory(dir=tmp_path) as tmp:
                root = prepare(path, Path(tmp) / "dataset", only=selector)
                _check_package(root, archive, category, item, friendly)
