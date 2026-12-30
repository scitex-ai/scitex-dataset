"""Exercise offline split isolation with invented local files."""

import json
import tarfile
from functools import partial

import pytest

from scitex_dataset.ai_for_science import corebench


@pytest.fixture
def staged(tmp_path):
    paths = corebench.resolve_paths("corebench", dataset_root=tmp_path)
    raw = paths.raw_dir
    (raw / "dataset").mkdir(parents=True)
    (raw / "capsules").mkdir()
    script = tmp_path / "main.py"
    script.write_text("print(1)")
    for cid, manifest in (
        ("capsule-1111111", raw / "dataset/core_train.json"),
        ("capsule-2222222", raw / "core_test.json"),
    ):
        record = {
            "capsule_id": cid,
            "task_prompt": "Run the script.",
            "results": [{"Count?": 12345}],
        }
        manifest.write_text(json.dumps([record]))
        with tarfile.open(raw / "capsules" / f"{cid}.tar.gz", "w:gz") as archive:
            archive.add(script, arcname="code/main.py")
    yield paths


@pytest.fixture(params=["symlink", "hardlink", "directory"])
def aliased_training(staged, request):
    alias = request.param
    training = staged.raw_dir / "dataset/core_train.json"
    other = staged.raw_dir / "core_test.json"
    training.unlink()
    if alias == "directory":
        alternate = training.parent.rename(staged.raw_dir / "alternate")
        other.rename(alternate / training.name)
        training.parent.symlink_to(alternate, target_is_directory=True)
    elif alias == "symlink":
        training.symlink_to(other)
    else:
        training.hardlink_to(other)
    return staged


@pytest.mark.parametrize("entry", [corebench.standardize, corebench.build_inventory])
def test_train_only_rejects_aliased_manifest(aliased_training, entry):
    # Arrange
    staged = aliased_training
    # Act
    run = partial(
        entry,
        raw_dir=staged.raw_dir,
        for_solver_dir=staged.for_solver_dir,
        eval_dir=staged.eval_dir,
        train_only=True,
    )
    # Assert
    with pytest.raises(ValueError, match="training manifest"):
        run()


@pytest.fixture(params=["missing", "invalid", "available"])
def staged_test_split(staged, request):
    source = request.param
    test_file = staged.raw_dir / "core_test.json"
    if source == "missing":
        test_file.unlink()
    elif source == "invalid":
        test_file.write_text("invalid JSON")
    return staged


def test_train_only_inventory_excludes_test_split(staged_test_split):
    # Arrange
    staged = staged_test_split
    # Act
    result = corebench.prepare(paths=staged, train_only=True, skip_download=True)
    # Assert
    assert result["inventory"]["summary"]["by_split"] == {"train": 1}


def test_train_only_excludes_test_ids_from_solver_and_grading_files(staged):
    # Arrange
    destinations = (staged.for_solver_dir, staged.eval_dir)
    # Act
    corebench.prepare(paths=staged, train_only=True, skip_download=True)
    # Assert
    assert not any(
        "capsule-2222222" in file.read_text()
        for directory in destinations
        for file in directory.rglob("*.json*")
    )


def test_train_only_requires_explicit_offline_mode(tmp_path):
    # Arrange
    options = dict(dataset_root=tmp_path, train_only=True)
    # Act
    prepare = partial(corebench.prepare, **options)
    # Assert
    with pytest.raises(ValueError, match="skip_download"):
        prepare()


def test_train_only_missing_source_requests_only_training_file(tmp_path):
    # Arrange
    options = dict(dataset_root=tmp_path, train_only=True, skip_download=True)
    # Act
    prepare = partial(corebench.prepare, **options)
    # Assert
    with pytest.raises(FileNotFoundError, match="(?s)^(?!.*core_test).*core_train"):
        prepare()


def test_train_only_rejects_existing_full_outputs(staged):
    # Arrange
    corebench.prepare(paths=staged, skip_download=True)
    # Act
    prepare = partial(
        corebench.prepare, paths=staged, train_only=True, skip_download=True
    )
    # Assert
    with pytest.raises(FileExistsError, match="fresh output"):
        prepare()


@pytest.fixture(params=["capsule-002", "capsule-1111111"])
def selection(staged, request):
    # Arrange a second training record without staging its archive.
    manifest = staged.raw_dir / "dataset/core_train.json"
    selected = json.loads(manifest.read_text())[0]
    selected["results"] = [
        {"Count?": 12345, "Total?": 67890},
        {"Count?": 12346, "Total?": 67890},
        {"Count?": 12347, "Total?": 67890},
    ]
    other = dict(selected, capsule_id="capsule-0000001", results=[{"Count?": 98765}])
    manifest.write_text(json.dumps([selected, other]))

    # Act
    result = corebench.prepare(
        paths=staged, train_only=True, skip_download=True, only=request.param
    )

    solver = staged.for_solver_dir / "capsule-002"
    lines = (staged.eval_dir / "answers.jsonl").read_text().splitlines()
    return solver, selected, result, [json.loads(line) for line in lines]


def test_selection_materializes_only_requested_directory(selection):
    # Arrange
    solver = selection[0]
    # Act
    directories = list(solver.parent.glob("capsule-*"))
    # Assert
    assert directories == [solver]


def test_selection_reports_unstaged_training_archive(selection):
    # Arrange
    result = selection[2]
    # Act
    missing = result["standardize"]["sources"]["missing"]
    # Assert
    assert missing == ["capsule-0000001"]


def test_selection_retains_full_private_training_catalog(selection):
    # Arrange
    answers = selection[3]
    # Act
    capsules = [row["meta"]["capsule_id"] for row in answers]
    # Assert
    assert sorted(capsules) == ["capsule-0000001"] + ["capsule-1111111"] * 6


def test_selected_training_capsule_keeps_all_matching_references(selection):
    # Arrange
    solver, selected, _, answers = selection
    tasks = (solver / "task.jsonl").read_text().splitlines()
    ids = {json.loads(line)["task_id"] for line in tasks}
    # Act
    matched = [row for row in answers if row["task_id"] in ids]
    # Assert
    assert {
        (
            row["meta"]["question"],
            row["meta"]["reference_run_index"],
            row["answer"]["value"],
        )
        for row in matched
    } == {
        (question, index, value)
        for index, run in enumerate(selected["results"])
        for question, value in run.items()
    }
