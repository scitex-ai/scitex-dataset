#!/usr/bin/env python3
"""Which places the answer mask replaces, and which questions it may ruin."""

import io
import json
import tarfile
import warnings

import pytest

from scitex_dataset.ai_for_science._leak_strip import _mask_value_leaks
from scitex_dataset.ai_for_science._masked_places import (
    find_masked_places,
    questions_to_check,
)
from scitex_dataset.ai_for_science._standardize import write_for_solver_per_capsule

PROGRAM = "METHOD = 'wilcoxon_signed'\nLIMIT = 0.8732\nprint(METHOD)\n"


@pytest.fixture
def project(tmp_path):
    folder = tmp_path / "input"
    (folder / "code").mkdir(parents=True)
    (folder / "code" / "run.py").write_text(PROGRAM)
    (folder / "notes.md").write_text("wilcoxon_signed, 0.8732 and 0.8732\n")
    (folder / "data.csv").write_text("a,b\n1,2\n")
    return folder


def _place(**kwargs):
    base = {"task_id": "t1", "file": "a.py", "words": 0, "numbers": 0}
    return {**base, "program": True, "breaks_python": False, **kwargs}


def test_each_file_and_question_is_one_place(project):
    # Arrange
    values = {"t1": ["wilcoxon_signed"], "t2": [0.8732], "t3": ["not in any file"]}
    # Act
    places = find_masked_places(project, values)
    # Assert
    assert [(p["file"], p["task_id"], p["words"], p["numbers"]) for p in places] == [
        ("notes.md", "t1", 1, 0),
        ("notes.md", "t2", 0, 2),
        ("code/run.py", "t1", 1, 0),
        ("code/run.py", "t2", 0, 1),
    ]


@pytest.mark.parametrize("suffix", [".sh", ".jl", ".m", ".do", ".SH"])
def test_script_mask_matches_question_report(tmp_path, suffix):
    # Arrange
    path = tmp_path / ("run" + suffix)
    path.write_text("method = 'wilcoxon_signed'\n")
    # Act
    places = find_masked_places(tmp_path, {"t1": ["wilcoxon_signed"]})
    _mask_value_leaks(tmp_path, ["wilcoxon_signed"])
    # Assert
    assert (questions_to_check(places), "wilcoxon_signed" in path.read_text()) == (
        ["t1"],
        False,
    )


def test_deep_expression_keeps_mask_report(tmp_path):
    # Arrange
    (tmp_path / "run.py").write_text(PROGRAM + "x = " + "+".join(["1"] * 12000))
    # Act
    places = find_masked_places(tmp_path, {"t1": ["wilcoxon_signed"]})
    # Assert
    assert questions_to_check(places) == ["t1"]


def test_parser_warnings_stay_out_of_report(tmp_path):
    # Arrange
    (tmp_path / "run.py").write_text(PROGRAM + r"pattern = '\d'")
    # Act
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        find_masked_places(tmp_path, {"t1": ["wilcoxon_signed"]})
    # Assert
    assert not caught


def test_every_masked_file_is_a_place(project):
    # Arrange
    values = {"t1": ["wilcoxon_signed"], "t2": [0.8732]}
    places = find_masked_places(project, values)
    # Act
    masked = _mask_value_leaks(project, ["wilcoxon_signed", 0.8732])
    # Assert
    assert sorted(masked) == sorted({str(project / p["file"]) for p in places})


def test_no_place_holds_an_answer(project):
    # Arrange
    values = {"t1": ["wilcoxon_signed"], "t2": [0.8732]}
    # Act
    written = json.dumps(find_masked_places(project, values))
    # Assert
    assert "wilcoxon" not in written and "0.8732" not in written


@pytest.mark.parametrize(
    "source, breaks",
    [("def wilcoxon_signed(a):\n    pass\n", True), ("x = 'wilcoxon_signed'\n", False)],
)
def test_a_program_that_no_longer_parses_is_named(tmp_path, source, breaks):
    # Arrange
    (tmp_path / "run.py").write_text(source)
    # Act
    (place,) = find_masked_places(tmp_path, {"t1": ["wilcoxon_signed"]})
    # Assert
    assert place["breaks_python"] is breaks


@pytest.mark.parametrize(
    "place, expected",
    [
        (_place(words=1), ["t1"]),
        (_place(numbers=1), []),
        (_place(words=1, program=False), []),
    ],
)
def test_a_word_inside_a_program_makes_a_question_to_check(place, expected):
    # Arrange
    places = [place, place]
    # Act
    found = questions_to_check(places)
    # Assert
    assert found == expected


@pytest.fixture
def prepared(tmp_path):
    """One project with two questions, prepared; (result, warnings, eval folder)."""
    raw, evaluation = tmp_path / "raw", tmp_path / "eval"
    raw.mkdir()
    with tarfile.open(raw / "p1.tar.gz", "w:gz") as archive:
        data = PROGRAM.encode()
        entry = tarfile.TarInfo("p1/code/run.py")
        entry.size = len(data)
        archive.addfile(entry, io.BytesIO(data))
    tasks = [
        {"task_id": t, "benchmark": "toy", "prompt": "?", "data": "p1.tar.gz"}
        for t in ("t1", "t2")
    ]
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        result = write_for_solver_per_capsule(
            for_solver_dir=tmp_path / "for_solver",
            tasks=tasks,
            raw_dir=raw,
            eval_dir=evaluation,
            answer_values={"t1": "wilcoxon_signed", "t2": 0.8732},
        )
    yield result, [str(w.message) for w in caught], evaluation


def test_preparing_names_the_question_to_check(prepared):
    # Arrange
    result, _, _ = prepared
    # Act
    named = result["questions_to_check"]
    # Assert
    assert named == ["t1"]


def test_preparing_warns_without_the_answer(prepared):
    # Arrange
    _, messages, _ = prepared
    # Act
    (message,) = [m for m in messages if "unanswerable" in m]
    # Assert
    assert "t1" in message and "wilcoxon" not in message


def test_the_places_are_kept_on_the_operator_side(prepared):
    # Arrange
    result, _, evaluation = prepared
    # Act
    kept = json.loads((evaluation / "masked_places.json").read_text())
    # Assert
    assert kept == result["masked_places"] and list(kept) == ["capsule-001"]


# EOF
