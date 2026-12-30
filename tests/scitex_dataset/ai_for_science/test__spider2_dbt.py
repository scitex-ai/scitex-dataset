"""Offline Spider source records with invented Git entries."""

from functools import partial
from zipfile import ZipFile

import pytest

from scitex_dataset.ai_for_science import _spider2_dbt as spider


@pytest.fixture
def project():
    question = {"instance_id": "demo001", "instruction": "Create a table."}
    entries = [
        ("dbt_project.yml", "100644", "blob", "1" * 40),
        ("profiles.yml", "100644", "blob", "2" * 40),
        ("target/run/old.sql", "100644", "blob", "3" * 40),
        ("target/manifest.json", "100644", "blob", "4" * 40),
        ("dbt_packages/utils", "160000", "commit", "5" * 40),
    ]
    record = spider._project_record(0, question, entries)
    record["source"]["filename"] = "example.duckdb"
    record["reference_source"]["filename"] = "example.duckdb"
    return record


def test_start_filename_preserves_digits_in_project_name(project):
    # Arrange
    question = {"instance_id": "demo9002", "instruction": "Create a table."}
    entries = [
        (name, "100644", "blob", oid)
        for name, oid in project["source"]["files"].items()
    ]
    # Act
    record = spider._project_record(1, question, entries)
    # Assert
    assert record["source"]["filename"] == "demo9.duckdb"


def test_project_without_sql_excludes_generated_files_and_external_links(project):
    # Arrange
    source = project["source"]
    # Act
    selected = set(source["files"])
    # Assert
    assert selected == {"dbt_project.yml", "profiles.yml"}


def test_external_package_needs_its_own_checkout(project):
    # Arrange
    source = project["source"]
    # Act
    required = source["external_commits"]
    # Assert
    assert required == {"dbt_packages/utils": "5" * 40}


def test_database_requirements_are_separate(project):
    # Arrange
    roles = ("source", "reference_source")
    # Act
    archives = [project[role]["database_archive"] for role in roles]
    # Assert
    assert archives == ["DBT_start_db.zip", "dbt_gold.zip"]


def test_task_contains_only_solver_fields(project):
    # Arrange
    task = project["task"]
    # Act
    fields = set(task)
    # Assert
    assert fields == {"task_id", "prompt", "data", "benchmark"}


def test_changed_question_source_rejected():
    # Arrange
    questions = b"{}"
    # Act
    define = spider.define_projects
    # Assert
    with pytest.raises(ValueError, match="question source"):
        define(questions, {})


def test_changed_evaluation_source_rejected():
    # Arrange
    data = b"{}"
    # Act
    read = spider._reference_names
    # Assert
    with pytest.raises(ValueError, match="evaluator metadata"):
        read(data)


def test_inventory_without_evaluator_cannot_map_databases(project, archives):
    # Arrange
    project["reference_source"].pop("filename")
    # Act
    error = pytest.raises(ValueError, match="Supply evaluator metadata")
    # Assert
    with error:
        archives()


@pytest.fixture
def archives(tmp_path, project):
    for name, subdir in ((spider.START_ARCHIVE, "raw"), (spider.GOLD_ARCHIVE, "gold")):
        with ZipFile(tmp_path / name, "w") as archive:
            archive.writestr(f"demo001/{subdir}/example.duckdb", subdir)
            archive.writestr("__MACOSX/demo001/example.duckdb", "ignored")
            archive.writestr("extra/example.duckdb", "unlisted")
    return partial(spider.map_databases, [project], tmp_path)


def test_same_database_name_keeps_separate_members(archives):
    # Arrange
    native = "demo001"
    # Act
    mapped = archives()["projects"][native]
    # Assert
    assert mapped == {
        "input": {"example.duckdb": "demo001/raw/example.duckdb"},
        "reference": {"example.duckdb": "demo001/gold/example.duckdb"},
    }


def test_wrong_start_in_correct_folder_rejected(tmp_path, archives):
    # Arrange
    with ZipFile(tmp_path / spider.START_ARCHIVE, "w") as archive:
        archive.writestr("demo001/other.duckdb", "different")
    # Act
    error = pytest.raises(ValueError, match="starting filename")
    # Assert
    with error:
        archives()


def test_only_configured_start_is_selected(tmp_path, archives):
    # Arrange
    with ZipFile(tmp_path / spider.START_ARCHIVE, "a") as archive:
        archive.writestr("demo001/extra.duckdb", "unconfigured")
    # Act
    selected = archives()["projects"]["demo001"]["input"]
    # Assert
    assert selected == {"example.duckdb": "demo001/raw/example.duckdb"}


def test_wrong_reference_filename_in_correct_folder_rejected(tmp_path, archives):
    # Arrange
    with ZipFile(tmp_path / spider.GOLD_ARCHIVE, "w") as archive:
        archive.writestr("demo001/other.duckdb", "different")
    # Act
    error = pytest.raises(ValueError, match="reference filename")
    # Assert
    with error:
        archives()


def test_only_evaluator_reference_is_selected(tmp_path, archives):
    # Arrange
    with ZipFile(tmp_path / spider.GOLD_ARCHIVE, "a") as archive:
        archive.writestr("demo001/alternative.duckdb", "unused")
    # Act
    selected = archives()["projects"]["demo001"]["reference"]
    # Assert
    assert selected == {"example.duckdb": "demo001/gold/example.duckdb"}


def test_unlisted_database_never_creates_a_project(archives):
    # Arrange
    expected = ["demo001"]
    # Act
    mapping = archives()
    # Assert
    assert (
        list(mapping["projects"]),
        mapping["extra_inputs"],
        mapping["extra_references"],
    ) == (expected, ["extra"], ["extra"])


@pytest.mark.parametrize("name", [spider.START_ARCHIVE, spider.GOLD_ARCHIVE])
def test_missing_project_database_rejected(tmp_path, archives, name):
    # Arrange
    with ZipFile(tmp_path / name, "w") as archive:
        archive.writestr("other/example.duckdb", "wrong project")
    # Act
    error = pytest.raises(ValueError, match="Missing database for demo001")
    # Assert
    with error:
        archives()


@pytest.mark.parametrize(
    "member", ["demo001/second/example.duckdb", "demo001/../other.duckdb", "/db.duckdb"]
)
def test_ambiguous_or_unsafe_destination_rejected(tmp_path, archives, member):
    # Arrange
    with ZipFile(tmp_path / spider.START_ARCHIVE, "a") as archive:
        archive.writestr(member, "invalid")
    # Act
    error = pytest.raises(ValueError, match="Duplicate database|Invalid database")
    # Assert
    with error:
        archives()


def test_single_archive_for_both_roles_rejected(tmp_path, project):
    # Arrange
    start = tmp_path / spider.START_ARCHIVE
    start.touch()
    (tmp_path / spider.GOLD_ARCHIVE).symlink_to(start)
    # Act
    check = partial(spider.map_databases, [project], tmp_path)
    # Assert
    with pytest.raises(ValueError, match="distinct"):
        check()
