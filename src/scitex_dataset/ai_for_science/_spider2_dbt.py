"""Host-only Spider 2.0-DBT source catalog. No project or database extraction."""

from __future__ import annotations

import hashlib
import json
import stat
from collections import defaultdict
from pathlib import Path, PurePosixPath
from zipfile import ZipFile

from ._capsule_layout import friendly_capsule_id

BENCHMARK = "spider2-dbt"
REVISION = "cafb867313aab4e674652054198f383cf4018943"
TREE_URL = (
    f"https://api.github.com/repos/xlang-ai/Spider2/git/trees/{REVISION}?recursive=1"
)
ROOT = "spider2-dbt/examples/"
QUESTIONS_URL = f"https://raw.githubusercontent.com/xlang-ai/Spider2/{REVISION}/{ROOT}spider2-dbt.jsonl"
_QUESTIONS_SHA256 = "a9c3e872df37749ffefcb16f66bc2e5450ceaa3de691c984d67e139f81b3fe76"
_TREE_SHA256 = "682960833c8051454293e7d39c8e0917b4ea7db34effc5da5ba4b2285f81f7e2"
START_ARCHIVE = "DBT_start_db.zip"
GOLD_ARCHIVE = "dbt_gold.zip"
_EVALUATION_PATH = "spider2-dbt/evaluation_suite/gold/spider2_eval.jsonl"
EVALUATION_URL = (
    f"https://raw.githubusercontent.com/xlang-ai/Spider2/{REVISION}/{_EVALUATION_PATH}"
)
_EVALUATION_SHA256 = "59abe98560f120abd7665b1c4abcc59664b17e8d70f3452cd18ba25fcecef501"


def _project_record(index, question, entries):
    """Map one project from verified metadata. Paths are project-relative."""
    native = question["instance_id"]
    task_id = f"{BENCHMARK}/{native}"
    files, generated, dependencies = {}, [], {}
    for name, mode, kind, oid in entries:
        if name.startswith("target/"):
            generated.append(name)
        elif kind == "commit":
            dependencies[name] = oid
        elif kind == "blob" and mode in ("100644", "100755"):
            files[name] = oid
        else:
            raise ValueError("Unsupported project entry")
    if not {"profiles.yml", "dbt_project.yml"} <= files.keys():
        raise ValueError("Missing dbt configuration")
    return {
        "task": {
            "task_id": task_id,
            "benchmark": BENCHMARK,
            "prompt": question["instruction"],
            "data": "./input",
        },
        "source": {
            "native_id": native,
            "friendly_id": friendly_capsule_id(index),
            "revision": REVISION,
            "project": ROOT + native,
            "files": files,
            "excluded_generated": generated,
            "external_commits": dependencies,
            "database_archive": START_ARCHIVE,
            "database_folder": native,
            # All 68 pinned dbt profiles omit the three-digit task suffix.
            "filename": f"{native[:-3]}.duckdb",
        },
        "reference_source": {
            "task_id": task_id,
            "database_archive": GOLD_ARCHIVE,
            "database_folder": native,
            "metadata": _EVALUATION_PATH,
        },
    }


def _reference_names(evaluation: bytes) -> dict[str, str]:
    """Read only the project ID and required filename from pinned metadata."""
    if hashlib.sha256(evaluation).hexdigest() != _EVALUATION_SHA256:
        raise ValueError("Unexpected Spider evaluator metadata")
    return {
        row["instance_id"]: row["evaluation"]["parameters"]["gold"]
        for row in map(json.loads, evaluation.splitlines())
    }


def define_projects(
    questions: bytes, tree: dict, *, evaluation: bytes | None = None
) -> list[dict]:
    """Check pinned JSONL and recursive Git tree before assigning stable IDs.

    Supply the pinned evaluation JSONL bytes for database mapping. Without
    them the result is a project inventory only.
    """
    if hashlib.sha256(questions).hexdigest() != _QUESTIONS_SHA256:
        raise ValueError("Unexpected Spider question source")
    if tree.get("sha") != REVISION or tree.get("truncated") is not False:
        raise ValueError("Expected complete Spider repository tree at pinned revision")
    entries = sorted(
        (item["path"], item["mode"], item["type"], item["sha"])
        for item in tree["tree"]
        if item["path"].startswith(ROOT)
    )
    encoded = json.dumps(entries, separators=(",", ":")).encode()
    if hashlib.sha256(encoded).hexdigest() != _TREE_SHA256:
        raise ValueError("Unexpected Spider project tree")
    projects = defaultdict(list)
    for path, mode, kind, oid in entries:
        native, sep, name = path[len(ROOT) :].partition("/")
        if sep and kind != "tree":
            projects[native].append((name, mode, kind, oid))
    rows = [json.loads(line) for line in questions.splitlines() if line.strip()]
    records = [
        _project_record(index, row, projects[row["instance_id"]])
        for index, row in enumerate(sorted(rows, key=lambda row: row["instance_id"]))
    ]
    if evaluation is not None:
        names = _reference_names(evaluation)
        for record in records:
            native = record["source"]["native_id"]
            record["reference_source"]["filename"] = names[native]
    return records


def _database_members(path: Path) -> dict[str, dict[str, str]]:
    """Mirror setup.py's per-project flattening using ZIP metadata only."""
    folders = defaultdict(dict)
    with ZipFile(path) as archive:
        for info in archive.infolist():
            name = info.orig_filename
            if name.startswith("__MACOSX/") or not name.endswith(".duckdb"):
                continue
            member = PurePosixPath(name)
            if (
                member.is_absolute()
                or len(member.parts) < 2
                or ".." in member.parts
                or str(member) != name
                or "\\" in name
                or ":" in name
                or "\x00" in name
                or stat.S_IFMT(info.external_attr >> 16) not in (0, stat.S_IFREG)
                or not info.file_size
                or info.flag_bits & 1
            ):
                raise ValueError(f"Invalid database member in {path.name}")
            group = folders[member.parts[0]]
            if member.name in group:
                raise ValueError(f"Duplicate database destination in {path.name}")
            group[member.name] = name
    return dict(folders)


def map_databases(projects: list[dict], directory: Path) -> dict:
    """Return host-only ZIP locations without opening any database.

    Each project needs its configured input and exact reference. Extra folders
    are reported separately and never create tasks. Names alone cannot verify
    the provenance or correctness of a database.
    """
    start = directory / START_ARCHIVE
    gold = directory / GOLD_ARCHIVE
    if start.samefile(gold):
        raise ValueError("Expected distinct starting and reference archives")
    inputs = _database_members(start)
    references = _database_members(gold)
    return _match_databases(projects, inputs, references)


def _match_databases(projects: list[dict], inputs: dict, references: dict) -> dict:
    assigned = {}
    gaps = []
    for project in projects:
        native = project["source"]["native_id"]
        if native in assigned:
            raise ValueError(f"Duplicate project {native}")
        expected = project["reference_source"].get("filename")
        if not expected:
            raise ValueError("Supply evaluator metadata to define_projects")
        configured = project["source"]["filename"]
        if native not in inputs:
            gaps.append(f"Missing database for {native} in {START_ARCHIVE}")
        elif configured not in inputs[native]:
            gaps.append(f"Wrong starting filename for {native}")
        if native not in references:
            gaps.append(f"Missing database for {native} in {GOLD_ARCHIVE}")
        elif expected not in references[native]:
            gaps.append(f"Wrong reference filename for {native}")
        elif configured in inputs.get(native, {}):
            assigned[native] = {
                "input": {configured: inputs[native][configured]},
                "reference": {expected: references[native][expected]},
            }
    if gaps:
        raise ValueError("; ".join(gaps))
    return {
        "projects": assigned,
        "extra_inputs": sorted(inputs.keys() - assigned.keys()),
        "extra_references": sorted(references.keys() - assigned.keys()),
    }
