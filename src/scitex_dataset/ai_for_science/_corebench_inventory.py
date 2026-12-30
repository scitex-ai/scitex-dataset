#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# File: src/scitex_dataset/ai_for_science/_corebench_inventory.py

"""Build CORE-Bench inventory rows, file counts and the host summary."""

from __future__ import annotations

import json
import os
from collections import Counter
from collections.abc import Callable, Iterable
from pathlib import Path
from typing import Optional

# File-extension buckets for inventory file-counting.
_PY_EXTS = (".py",)
_R_EXTS = (".r", ".rmd")
_IPYNB_EXTS = (".ipynb",)
_DATA_EXTS = (
    ".csv",
    ".tsv",
    ".npy",
    ".h5",
    ".parquet",
    ".rds",
    ".rdata",
    ".mat",
    ".json",
    ".xlsx",
)


def _classify_capsule_files(capsule_dir: Path) -> Optional[dict]:
    """Walk a downloaded capsule directory and count files by extension."""
    if not capsule_dir.exists():
        return None
    n_py = n_r = n_ipynb = n_data = 0
    has_dockerfile = False
    for _root, _dirs, files in os.walk(capsule_dir):
        for f in files:
            fl = f.lower()
            if fl.endswith(_PY_EXTS):
                n_py += 1
            elif fl.endswith(_R_EXTS):
                n_r += 1
            elif fl.endswith(_IPYNB_EXTS):
                n_ipynb += 1
            elif fl in ("dockerfile",) or fl.startswith("dockerfile"):
                has_dockerfile = True
            elif fl.endswith(_DATA_EXTS):
                n_data += 1
    return {
        "n_python_files": n_py,
        "n_r_files": n_r,
        "n_notebooks": n_ipynb,
        "has_dockerfile": has_dockerfile,
        "n_data_files": n_data,
    }


def inventory_rows(
    entries: Iterable[dict],
    split: str,
    capsule_cache: Path,
    *,
    split_record: Callable[[dict], tuple[list[dict], list[dict]]],
    reference_schema: str,
) -> list[dict]:
    """Collect one metadata row per assigned question."""
    rows: list[dict] = []
    for entry in entries:
        tasks, answers = split_record(entry)
        cid = entry["capsule_id"]
        lang = entry.get("language", "Unknown")
        file_stats = _classify_capsule_files(capsule_cache / cid)
        reference_counts = Counter(answer["task_id"] for answer in answers)
        for task in tasks:
            rows.append(
                {
                    "task_id": task["task_id"],
                    "paper_id": cid,
                    "split": split,
                    "difficulty": None,
                    "reference_schema": reference_schema,
                    "reference_count": reference_counts[task["task_id"]],
                    "primary_language": lang,
                    "field": entry.get("field"),
                    "n_python_files": file_stats["n_python_files"]
                    if file_stats
                    else None,
                    "n_r_files": file_stats["n_r_files"] if file_stats else None,
                    "n_notebooks": file_stats["n_notebooks"] if file_stats else None,
                    "has_dockerfile": file_stats["has_dockerfile"]
                    if file_stats
                    else None,
                    "n_data_files": file_stats["n_data_files"] if file_stats else None,
                }
            )
    return rows


def write_inventory(
    rows: list[dict],
    *,
    for_solver_dir: Path,
    n_train: int,
    n_test: int,
    reference_schema: str,
    cache_present: bool,
) -> dict:
    """Validate question identities and write the host catalog."""
    if len({row["task_id"] for row in rows}) != len(rows):
        raise ValueError("corebench: duplicate assigned question identity in inventory")

    summary = {
        "n_capsules_total": n_train + n_test,
        "n_capsules_train": n_train,
        "n_capsules_test": n_test,
        "n_tasks_total": len(rows),
        "n_reference_samples": sum(r["reference_count"] for r in rows),
        "n_tasks_python": sum(1 for r in rows if r["primary_language"] == "Python"),
        "n_tasks_r": sum(1 for r in rows if r["primary_language"] == "R"),
        "by_primary_language": dict(Counter(r["primary_language"] for r in rows)),
        "by_difficulty": {},  # Reference positions are not difficulty labels.
        "reference_schema": reference_schema,
        "by_split": dict(Counter(r["split"] for r in rows)),
        "by_field": dict(Counter(r["field"] for r in rows)),
        "capsule_code_in_repo": cache_present,
    }

    for_solver_dir.mkdir(parents=True, exist_ok=True)
    out = for_solver_dir / "inventory.json"
    out.write_text(
        json.dumps({"summary": summary, "tasks": rows}, indent=2),
        encoding="utf-8",
    )
    return {"output": str(out), "n_tasks": len(rows), "summary": summary}


__all__ = ["_classify_capsule_files", "inventory_rows", "write_inventory"]

# EOF
