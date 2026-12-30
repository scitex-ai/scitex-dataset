"""Host-only source definitions for SpreadsheetBench 2 Verified.

Build records from the three public manifests and ZIP member names, without
extracting workbooks. This is a catalog mapping, not a workbook grader.
"""

from __future__ import annotations

import re
from collections.abc import Iterable, Mapping
from pathlib import PurePosixPath

from ._capsule_layout import friendly_capsule_id
from ._sources import classify_capsule_sources
from ._spreadsheetbench_contract import BENCHMARK as BENCHMARK

REPOSITORY = "KAKA22/SpreadsheetBench-v2"
REVISION = "639f0bb8ddcc547cc35d40b8270458935cc8da64"
ROOT = "spreadsheetbench-v2-verified"
ARCHIVE_URL = (
    f"https://huggingface.co/datasets/{REPOSITORY}/resolve/{REVISION}/{ROOT}.zip"
)
CATEGORY_COUNTS = {"Debugging": 99, "Financial_Model": 67, "Template": 81}
REFERENCE_FIELD = "workbook"


def _member(category: str, path: str) -> str:
    relative = PurePosixPath(path)
    if (
        relative.is_absolute()
        or ".." in relative.parts
        or str(relative) != path
        or "\\" in path
        or relative.suffix.lower() != ".xlsx"
    ):
        raise ValueError("Invalid workbook path")
    return f"{ROOT}/{category}/{path}"


def define_capsules(
    manifests: Mapping[str, Iterable[dict]], members: Iterable[str]
) -> list[dict]:
    """Map the full catalog before selection so friendly IDs remain stable.

    Only the task and the input workbook renamed to input/input.xlsx belong
    in the solver view. All other records are private to the host.
    """
    names = list(members)
    available = set(names)
    if len(names) != len(available) or set(manifests) != set(CATEGORY_COUNTS):
        raise ValueError("Ambiguous archive or missing category")
    catalog = {}
    inputs = set()
    references = set()
    for category, expected in CATEGORY_COUNTS.items():
        rows = list(manifests[category])
        if len(rows) != expected:
            raise ValueError(f"Unexpected task count for {category}")
        for row in rows:
            ident = row["id"]
            native = f"{category}-{ident}"
            if not re.fullmatch(r"[0-9]{2}_[0-9]{2}", ident) or native in catalog:
                raise ValueError("Invalid or duplicate task ID")
            source = _member(category, row["spreadsheet_path"])
            golden = _member(category, row["golden_response_path"])
            if source not in available or golden not in available or source in inputs:
                raise ValueError("Missing workbook or duplicate input")
            if not row["instruction"].strip() or not row["answer_position"].strip():
                raise ValueError("Missing instruction or target cells")
            inputs.add(source)
            references.add(golden)
            catalog[native] = row, source, golden
    if inputs & references:
        raise ValueError("A reference workbook is also an input")
    if len(references) != 111:
        raise ValueError("Unexpected number of reference workbooks")
    records = []
    for index, native in enumerate(sorted(catalog)):
        row, source, golden = catalog[native]
        task_id = f"{BENCHMARK}/{native}"
        records.append(
            {
                "task": {
                    "task_id": task_id,
                    "benchmark": BENCHMARK,
                    "prompt": row["instruction"],
                    "data": "./input",
                },
                "reference": {
                    "task_id": task_id,
                    "answer": {
                        REFERENCE_FIELD: golden,
                        "answer_position": row["answer_position"],
                    },
                },
                "source": {
                    "friendly_id": friendly_capsule_id(index),
                    "native_id": native,
                    "benchmark": BENCHMARK,
                    **classify_capsule_sources(["input.xlsx"]),
                },
                "input_member": source,
            }
        )
    return records
