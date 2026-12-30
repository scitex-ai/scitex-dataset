"""SpreadsheetBench host metadata and solver boundary."""

import pytest

from scitex_dataset.ai_for_science._spreadsheetbench import (
    CATEGORY_COUNTS,
    ROOT,
    define_capsules,
)
from scitex_dataset.ai_for_science._standardize import TASK_KEYS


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


def test_records(catalog):
    manifests, members = catalog
    records = define_capsules(manifests, members)
    assert len({r["task"]["task_id"] for r in records}) == 247
    for i, record in enumerate(records, 1):
        task = record["task"]
        assert tuple(task) == TASK_KEYS
        assert task["data"] == "./input"
        assert task["task_id"] == record["reference"]["task_id"]
        assert record["reference"]["answer"]["workbook"] in members
        assert record["reference"]["answer"]["answer_position"] == "Sheet1!B2"
        assert record["source"]["sources"] == ["input.xlsx"]
        assert record["source"]["friendly_id"] == f"capsule-{i:03}"
    manifests["Debugging"].reverse()
    assert define_capsules(manifests, members) == records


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
    manifests, members = catalog
    manifests["Debugging"][0].update(change)
    with pytest.raises(ValueError):
        define_capsules(manifests, members)


def test_incomplete_catalog(catalog):
    manifests, members = catalog
    manifests["Template"].pop()
    with pytest.raises(ValueError, match="task count"):
        define_capsules(manifests, members)


@pytest.fixture
def local_zip(catalog, tmp_path):
    import json
    from zipfile import ZipFile

    manifests, members = catalog
    path = tmp_path / "example.zip"
    with ZipFile(path, "w") as z:
        for category, rows in manifests.items():
            z.writestr(f"{ROOT}/{category}/dataset.json", json.dumps(rows))
        for name in members:
            z.writestr(name, b"PRIVATE" if "/references/" in name else b"INPUT")
    return path


@pytest.mark.parametrize("selector", ["Debugging-01_02", "capsule-002"])
def test_selected_capsule(local_zip, tmp_path, selector):
    import json
    from zipfile import ZipFile

    from scitex_dataset.ai_for_science._spreadsheetbench_prepare import _write_selected

    root = tmp_path / "prepared"
    with ZipFile(local_zip) as z:
        _write_selected(z, root, selector)
    solver = root / "for_solver" / "capsule-002"
    private = root / "eval"
    files = [p for p in solver.rglob("*") if p.is_file()]
    assert {p.relative_to(solver).as_posix() for p in files} == {
        "input/input.xlsx",
        "README.md",
        "task.jsonl",
        "submission.schema.json",
        "submission.example.json",
    }
    for p in files:
        assert not p.is_symlink()
        assert all(
            x not in p.read_bytes() for x in (b"PRIVATE", b"Sheet1!B2", b"references/")
        )
    assert (solver / "input/input.xlsx").read_bytes() == b"INPUT"
    task = json.loads((solver / "task.jsonl").read_text())
    answer = json.loads((private / "answers.jsonl").read_text())
    assert task["task_id"] == answer["task_id"]
    assert (private / answer["answer"]["workbook"]).read_bytes() == b"PRIVATE"
    assert answer["answer"]["answer_position"] == "Sheet1!B2"
    assert len((solver.parent / "index.jsonl").read_text().splitlines()) == 247
    assert len(list(solver.parent.glob("capsule-*"))) == 1
    assert "eval/reference.xlsx" in (root / ".scitex/dataset/MANIFEST.yaml").read_text()


def test_offline_rejections(local_zip, tmp_path):
    from zipfile import ZipFile

    from scitex_dataset.ai_for_science._spreadsheetbench_prepare import (
        _write_selected,
        prepare,
    )

    dest = tmp_path / "output"
    with pytest.raises(ValueError, match="checksum"):
        prepare(local_zip, dest, only="capsule-001")
    with ZipFile(local_zip) as z, pytest.raises(KeyError):
        _write_selected(z, dest, "capsule-999")
    assert not dest.exists()
    dest.mkdir()
    with pytest.raises(FileExistsError):
        prepare(local_zip, dest, only="capsule-001")


def test_public_submission_roundtrip(local_zip, tmp_path):
    import json
    from zipfile import ZipFile

    from jsonschema import Draft7Validator

    from scitex_dataset.ai_for_science import validate_submission
    from scitex_dataset.ai_for_science._spreadsheetbench_prepare import _write_selected
    from scitex_dataset.ai_for_science._validate import read_public_task_contract

    root = tmp_path / "prepared"
    with ZipFile(local_zip) as z:
        _write_selected(z, root, "capsule-002")
    solver = root / "for_solver" / "capsule-002"
    public = read_public_task_contract(solver)
    assert public["ok"] and public["scope"] == "selected"
    catalog = read_public_task_contract(solver.parent)
    assert catalog["ok"] and len(catalog["task_ids"]) == 247
    example = json.loads((solver / "submission.example.json").read_text())

    def check(rows):
        return validate_submission(
            public["benchmark"],
            rows,
            expected_task_ids=public["task_ids"],
            expected_answer_types=public["answer_types"],
        )

    schema = json.loads((solver / "submission.schema.json").read_text())
    Draft7Validator.check_schema(schema)
    validator = Draft7Validator(schema)
    assert check(example) == {"ok": True, "errors": []}
    assert validator.is_valid(example)
    wrong_task = [dict(example[0], task_id=catalog["task_ids"][0])]
    for invalid in (
        [],
        example * 2,
        wrong_task,
        [dict(example[0], answer=None, reason=" ")],
    ):
        assert not check(invalid)["ok"]
        assert not validator.is_valid(invalid)
    for value in ("../eval/reference.xlsx", "input/input.xlsx", "", 1, None):
        invalid = [dict(example[0], answer=value)]
        assert not check(invalid)["ok"]
        assert not validator.is_valid(invalid)
    abstention = [dict(example[0], answer=None, reason="Unable to submit")]
    assert check(abstention)["ok"]
    assert validator.is_valid(abstention)


def test_batch_selection(local_zip, tmp_path):
    from zipfile import ZipFile

    from scitex_dataset.ai_for_science._spreadsheetbench_prepare import (
        _write_selected,
        prepare_many,
    )

    dest = tmp_path / "batch"
    with pytest.raises(TypeError):
        prepare_many(local_zip, dest, only="capsule-002")
    with pytest.raises(ValueError, match="checksum"):
        prepare_many(local_zip, dest, only=["capsule-002"])
    with ZipFile(local_zip) as z:
        with pytest.raises(ValueError, match="at least one"):
            _write_selected(z, dest, ())
        with pytest.raises(ValueError, match="Duplicate"):
            _write_selected(z, dest, ("capsule-002", "Debugging-01_02"))
        with pytest.raises(KeyError):
            _write_selected(z, dest, ("capsule-002", "../other"))
        assert not dest.exists()
        _write_selected(z, dest, ("Debugging-01_02", "capsule-001"))
    assert {p.name for p in dest.iterdir()} == {"capsule-001", "capsule-002"}
    for root in dest.iterdir():
        solver = root / "for_solver"
        assert list(solver.glob("capsule-*")) == [solver / root.name]
        assert (root / "eval/reference.xlsx").read_bytes() == b"PRIVATE"
        assert (solver / root.name / "input/input.xlsx").read_bytes() == b"INPUT"
