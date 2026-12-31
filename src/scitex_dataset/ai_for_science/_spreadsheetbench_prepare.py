"""Offline SpreadsheetBench preparation. Mount only the selected capsule directory."""

from __future__ import annotations

import hashlib
import json
import shutil
from collections.abc import Iterable
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile

from ._manifest import write_manifest
from ._sources import write_sources
from ._spreadsheetbench import (
    ARCHIVE_URL,
    BENCHMARK,
    CATEGORY_COUNTS,
    REVISION,
    ROOT,
    define_capsules,
)
from ._spreadsheetbench_contract import OUTPUT_NAME
from ._standardize import submission_schema_for_tasks

# SHA-256 from the Git LFS pointer at REVISION.
ARCHIVE_SHA256 = "217f73179be93137f0c56e33c926e2ac9501398b6db506d2f14c017912d06d1c"


def _json(path: Path, value: object) -> None:
    path.write_text(
        json.dumps(value, ensure_ascii=False, sort_keys=True) + "\n", encoding="utf-8"
    )


def _copy(z: ZipFile, member: str, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with z.open(member) as source, path.open("xb") as target:
        shutil.copyfileobj(source, target)


def _write_selected(z: ZipFile, root: Path, only: str | tuple[str, ...]) -> None:
    manifests = {
        category: json.loads(z.read(f"{ROOT}/{category}/dataset.json"))
        for category in CATEGORY_COUNTS
    }
    records = define_capsules(manifests, z.namelist())
    by_id = {
        record["source"][key]: record
        for record in records
        for key in ("friendly_id", "native_id")
    }
    single = isinstance(only, str)
    selections = {}
    for selector in (only,) if single else only:
        if selector not in by_id:
            raise KeyError(f"Unknown SpreadsheetBench capsule: {selector}")
        record = by_id[selector]
        friendly = record["source"]["friendly_id"]
        if friendly in selections:
            raise ValueError(f"Duplicate SpreadsheetBench capsule: {friendly}")
        selections[friendly] = record
    if not selections:
        raise ValueError("Select at least one SpreadsheetBench capsule")
    for friendly, record in selections.items():
        target = root if single else root / friendly
        _write_capsule(z, target, records, record)


def _write_capsule(z: ZipFile, root: Path, records: list[dict], selected: dict) -> None:
    source, task = selected["source"], selected["task"]
    friendly = source["friendly_id"]
    solver = root / "for_solver" / friendly
    private = root / "eval"
    _copy(z, selected["input_member"], solver / "input" / "input.xlsx")
    _json(solver / "task.jsonl", task)
    schema = submission_schema_for_tasks([task])
    schema["minItems"] = schema["maxItems"] = 1
    properties = schema["items"]["properties"]
    properties["task_id"]["const"] = task["task_id"]
    properties["answer"]["enum"] = [OUTPUT_NAME, None]
    schema["items"]["if"] = {"properties": {"answer": {"type": "null"}}}
    schema["items"]["then"] = {
        "required": ["reason"],
        "properties": {"reason": {"type": "string", "pattern": r"\S"}},
    }
    _json(solver / "submission.schema.json", schema)
    _json(
        solver / "submission.example.json",
        [{"task_id": task["task_id"], "answer": OUTPUT_NAME}],
    )
    (solver / "README.md").write_text(
        f"# {friendly}\n\nRead task.jsonl and edit a copy of input/input.xlsx. "
        f"Save the edited workbook as {OUTPUT_NAME} and submit it with a JSON array "
        "following submission.example.json and submission.schema.json. "
        "Keep the task ID unchanged.\n",
        encoding="utf-8",
    )
    reference = selected["reference"]
    golden = reference["answer"]["workbook"]
    _copy(z, golden, private / "reference.xlsx")
    reference["answer"]["workbook"] = "reference.xlsx"
    _json(private / "answers.jsonl", reference)
    write_sources(private, [source])
    _json(
        private / "origin.json",
        {
            "task_id": task["task_id"],
            "input_member": selected["input_member"],
            "reference_member": golden,
            "archive_sha256": ARCHIVE_SHA256,
        },
    )
    with (root / "for_solver" / "index.jsonl").open("w", encoding="utf-8") as index:
        for record in records:
            meta = record["source"]
            entry = {
                key: meta[key] for key in ("friendly_id", "native_id", "benchmark")
            }
            entry.update(dir=meta["friendly_id"], task_ids=[record["task"]["task_id"]])
            index.write(json.dumps(entry, sort_keys=True) + "\n")
    write_manifest(
        manifest_dir=root / ".scitex" / "dataset",
        id=BENCHMARK,
        name="SpreadsheetBench 2 Verified",
        version=REVISION,
        source_url=ARCHIVE_URL,
        benchmark=BENCHMARK,
        tracked_paths=root.rglob("*"),
        tracked_root=root,
    )


def prepare(archive: Path, destination: Path, *, only: str) -> Path:
    """Prepare one friendly or native ID in a fresh directory from the pinned ZIP.

    Workbook bytes are copied unchanged. Inspect inputs for embedded leaks
    before use. The package's scalar scorer cannot grade workbook submissions.
    """
    if not isinstance(only, str):
        raise TypeError("Expected one capsule ID")
    return _prepare(archive, destination, only)


def prepare_many(archive: Path, destination: Path, *, only: Iterable[str]) -> Path:
    """Stage independent packages under destination/capsule-NNN in one pass.

    Supply distinct native or friendly IDs. Mount only the inner
    capsule-NNN/for_solver/capsule-NNN directory for each solver.
    """
    if isinstance(only, str):
        raise TypeError("Expected an iterable of capsule IDs, not a string")
    return _prepare(archive, destination, tuple(only))


def _prepare(archive: Path, destination: Path, only: str | tuple[str, ...]) -> Path:
    archive, destination = Path(archive), Path(destination)
    if destination.exists() or destination.is_symlink():
        raise FileExistsError(destination)
    with archive.open("rb") as stream:
        digest = hashlib.sha256()
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
        if digest.hexdigest() != ARCHIVE_SHA256:
            raise ValueError("SpreadsheetBench ZIP checksum mismatch")
        stream.seek(0)
        destination.parent.mkdir(parents=True, exist_ok=True)
        with TemporaryDirectory(dir=destination.parent) as staging:
            root = Path(staging) / "dataset"
            root.mkdir(mode=0o700)
            with ZipFile(stream) as z:
                _write_selected(z, root, only)
            root.rename(destination)
    return destination
