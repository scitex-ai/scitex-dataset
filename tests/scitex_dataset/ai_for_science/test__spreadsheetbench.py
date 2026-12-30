"""SpreadsheetBench host metadata and solver boundary."""

import json
from zipfile import ZipFile

import pytest
from jsonschema import Draft7Validator

from scitex_dataset.ai_for_science._spreadsheetbench import (
    CATEGORY_COUNTS,
    ROOT,
    define_capsules,
)
from scitex_dataset.ai_for_science._spreadsheetbench_prepare import (
    _write_selected,
    prepare,
    prepare_many,
)
from scitex_dataset.ai_for_science._standardize import TASK_KEYS
from scitex_dataset.ai_for_science._validate import (
    read_public_task_contract,
    validate_submission,
)


@pytest.fixture
def catalog():
    manifests, members = {}, set()
    for category, count in CATEGORY_COUNTS.items():
        rows = []
        for i in range(count):
            ident = f"{i // 10 + 1:02}_{i % 10 + 1:02}"
            source = f"files/{ident}.xlsx"
            ref = f"references/{i // 10 if category == 'Debugging' else 0}.xlsx"
            if category == "Template":
                ref = f"references/{i}.xlsx"
            if category == "Financial_Model":
                ref = f"references/{i % 20}.xlsx"
            rows.append(
                dict(
                    id=ident,
                    instruction="Repair the workbook.",
                    spreadsheet_path=source,
                    golden_response_path=ref,
                    answer_position="Sheet1!B2",
                )
            )
            members.update(f"{ROOT}/{category}/{path}" for path in (source, ref))
        manifests[category] = rows
    return manifests, sorted(members)


def test_unique_task_ids(catalog):
    # Arrange
    manifests, members = catalog
    # Act
    records = define_capsules(manifests, members)
    # Assert
    assert len({r["task"]["task_id"] for r in records}) == 247


def test_catalog_order_is_stable(catalog):
    # Arrange
    manifests, members = catalog
    expected = define_capsules(manifests, members)
    manifests["Debugging"].reverse()
    # Act
    records = define_capsules(manifests, members)
    # Assert
    assert records == expected


def test_task_reference_and_source_alignment(catalog):
    # Arrange
    manifests, members = catalog
    # Act
    records = define_capsules(manifests, members)
    # Assert
    for i, record in enumerate(records, 1):
        task = record["task"]
        ref = record["reference"]
        assert (
            tuple(task),
            task["data"],
            task["task_id"],
            ref["answer"]["workbook"] in members,
            ref["answer"]["answer_position"],
            record["source"]["sources"],
            record["source"]["friendly_id"],
        ) == (
            TASK_KEYS,
            "./input",
            ref["task_id"],
            True,
            "Sheet1!B2",
            ["input.xlsx"],
            f"capsule-{i:03}",
        )


@pytest.mark.parametrize(
    "change",
    [
        {"id": "01_02"},
        {"spreadsheet_path": "../hidden.xlsx"},
        {"spreadsheet_path": "references/0.xlsx"},
        {"spreadsheet_path": "files/01_02.xlsx"},
        {"instruction": " "},
        {"answer_position": ""},
        {"golden_response_path": "missing.xlsx"},
    ],
)
def test_reject_bad_row(catalog, change):
    # Arrange
    manifests, members = catalog
    # Act
    manifests["Debugging"][0].update(change)
    # Assert
    with pytest.raises(ValueError):
        define_capsules(manifests, members)


def test_incomplete_catalog_rejected(catalog):
    # Arrange
    manifests, members = catalog
    # Act
    manifests["Template"].pop()
    # Assert
    with pytest.raises(ValueError, match="task count"):
        define_capsules(manifests, members)


@pytest.fixture
def local_zip(catalog, tmp_path):
    manifests, members = catalog
    path = tmp_path / "example.zip"
    with ZipFile(path, "w") as z:
        for category, rows in manifests.items():
            z.writestr(f"{ROOT}/{category}/dataset.json", json.dumps(rows))
        for name in members:
            z.writestr(name, b"PRIVATE" if "/references/" in name else b"INPUT")
    return path


@pytest.fixture(params=["Debugging-01_02", "capsule-002"])
def selected(local_zip, tmp_path, request):
    root = tmp_path / "prepared"
    with ZipFile(local_zip) as z:
        _write_selected(z, root, request.param)
    return root / "for_solver" / "capsule-002", root / "eval"


def test_solver_file_list(selected):
    # Arrange
    solver, _ = selected
    # Act
    files = {p.relative_to(solver).as_posix() for p in solver.rglob("*") if p.is_file()}
    # Assert
    assert files == {
        "input/input.xlsx",
        "README.md",
        "task.jsonl",
        "submission.schema.json",
        "submission.example.json",
    }


def test_solver_excludes_private_content_and_links(selected):
    # Arrange
    solver, _ = selected
    forbidden = (b"PRIVATE", b"Sheet1!B2", b"references/")
    # Act
    leaks = [
        p
        for p in solver.rglob("*")
        if p.is_symlink()
        or (p.is_file() and any(x in p.read_bytes() for x in forbidden))
    ]
    # Assert
    assert leaks == []


def test_reference_matches_public_task(selected):
    # Arrange
    solver, private = selected
    # Act
    task = json.loads((solver / "task.jsonl").read_text())
    answer = json.loads((private / "answers.jsonl").read_text())
    # Assert
    assert (
        task["task_id"],
        (private / answer["answer"]["workbook"]).read_bytes(),
        answer["answer"]["answer_position"],
        (solver / "input/input.xlsx").read_bytes(),
    ) == (answer["task_id"], b"PRIVATE", "Sheet1!B2", b"INPUT")


def test_selection_preserves_complete_index(selected):
    # Arrange
    solver, _ = selected
    # Act
    index = (solver.parent / "index.jsonl").read_text().splitlines()
    # Assert
    assert (len(index), list(solver.parent.glob("capsule-*"))) == (247, [solver])


def test_manifest_tracks_private_workbook(selected):
    # Arrange
    _, private = selected
    # Act
    manifest = (private.parent / ".scitex/dataset/MANIFEST.yaml").read_text()
    # Assert
    assert "eval/reference.xlsx" in manifest


@pytest.mark.parametrize("many", [False, True])
def test_unverified_archive_is_rejected(local_zip, tmp_path, many):
    # Arrange
    dest = tmp_path / "output"
    # Act
    writer, selector = (
        (prepare_many, ["capsule-001"]) if many else (prepare, "capsule-001")
    )
    # Assert
    with pytest.raises(ValueError, match="checksum"):
        writer(local_zip, dest, only=selector)


def test_existing_destination_is_rejected(local_zip, tmp_path):
    # Arrange
    dest = tmp_path / "output"
    # Act
    dest.mkdir()
    # Assert
    with pytest.raises(FileExistsError):
        prepare(local_zip, dest, only="capsule-001")


def test_batch_rejects_single_string(local_zip, tmp_path):
    # Arrange
    dest = tmp_path / "output"
    # Act
    selector = "capsule-002"
    # Assert
    with pytest.raises(TypeError):
        prepare_many(local_zip, dest, only=selector)


@pytest.fixture(
    params=[
        ("capsule-999", KeyError, "Unknown"),
        ((), ValueError, "at least one"),
        (("capsule-002", "Debugging-01_02"), ValueError, "Duplicate"),
        (("capsule-002", "../other"), KeyError, "Unknown"),
    ],
)
def rejected_selection(local_zip, tmp_path, request):
    selection, error, pattern = request.param
    dest = tmp_path / "batch"
    with ZipFile(local_zip) as z, pytest.raises(error, match=pattern):
        _write_selected(z, dest, selection)
    return dest


def test_invalid_selection_leaves_no_output(rejected_selection):
    # Arrange
    dest = rejected_selection
    # Act
    created = dest.exists()
    # Assert
    assert not created


def test_batch_preserves_separate_workbooks(local_zip, tmp_path):
    # Arrange
    dest = tmp_path / "batch"
    # Act
    with ZipFile(local_zip) as z:
        _write_selected(z, dest, ("Debugging-01_02", "capsule-001"))
    actual = {
        root.name: (
            sorted(p.name for p in (root / "for_solver").glob("capsule-*")),
            (root / "eval/reference.xlsx").read_bytes(),
            (root / "for_solver" / root.name / "input/input.xlsx").read_bytes(),
        )
        for root in dest.iterdir()
    }
    # Assert
    assert actual == {
        name: ([name], b"PRIVATE", b"INPUT") for name in ("capsule-001", "capsule-002")
    }


def test_selected_and_catalog_contracts(selected):
    # Arrange
    solver, _ = selected
    # Act
    public = read_public_task_contract(solver)
    catalog = read_public_task_contract(solver.parent)
    # Assert
    assert (public["ok"], public["scope"], catalog["ok"], len(catalog["task_ids"])) == (
        True,
        "selected",
        True,
        247,
    )


@pytest.mark.parametrize(
    "case,valid",
    [
        ("example", True),
        ("empty", False),
        ("duplicate", False),
        ("wrong_task", False),
        ("blank_reason", False),
        ("abstain", True),
        ("../eval/reference.xlsx", False),
        ("input/input.xlsx", False),
        ("", False),
        (1, False),
        (None, False),
    ],
)
def test_submission_schema_matches_validator(selected, case, valid):
    # Arrange
    solver, _ = selected
    public = read_public_task_contract(solver)
    catalog = read_public_task_contract(solver.parent)
    example = json.loads((solver / "submission.example.json").read_text())
    item = example[0]
    rows = {
        "example": example,
        "empty": [],
        "duplicate": example * 2,
        "wrong_task": [dict(item, task_id=catalog["task_ids"][0])],
        "blank_reason": [dict(item, answer=None, reason=" ")],
        "abstain": [dict(item, answer=None, reason="Unable to submit")],
    }.get(case, [dict(item, answer=case)])
    schema = json.loads((solver / "submission.schema.json").read_text())
    Draft7Validator.check_schema(schema)
    # Act
    result = validate_submission(
        public["benchmark"],
        rows,
        expected_task_ids=public["task_ids"],
        expected_answer_types=public["answer_types"],
    )
    accepted = Draft7Validator(schema).is_valid(rows)
    # Assert
    assert (result["ok"], accepted, bool(result["errors"])) == (valid, valid, not valid)
