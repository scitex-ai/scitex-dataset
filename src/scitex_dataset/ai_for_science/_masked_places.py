#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# File: src/scitex_dataset/ai_for_science/_masked_places.py

"""Where the answer mask replaced something, and which questions it may have ruined.

Masking (:func:`._leak_strip._mask_value_leaks`) hides an answer wherever it
stands in a shipped text file. When the answer is a WORD that a shipped
program works with (the name of a method, a column, a class), the program
loses that word and the question can no longer be answered from the project:
every solver fails it, whatever it does. The mask cannot tell the two cases
apart, so nothing is decided here; every place is written down for the
operator, and the questions to look at by hand are named.

The record holds file names and counts, never an answer, and belongs to the
operator side (``eval/``).
"""

from __future__ import annotations

import ast
import os
import warnings
from pathlib import Path

from ._leak_strip import (
    _PROGRAM_EXTS,
    _answer_targets,
    _is_value_scan_target,
    _leak_spans,
    _redact_text,
)


def _is_program(path: Path, text: str) -> bool:
    """Source code by its extension, or an extensionless script with a ``#!`` line."""
    return path.suffix.lower() in _PROGRAM_EXTS or (
        not path.suffix and text.startswith("#!")
    )


def _parses(text: str) -> bool:
    try:
        with warnings.catch_warnings():
            warnings.simplefilter("ignore", SyntaxWarning)
            warnings.simplefilter("ignore", DeprecationWarning)
            ast.parse(text)
    except (SyntaxError, ValueError, RecursionError, MemoryError):
        return False
    return True


def find_masked_places(
    input_dir: Path, values_by_task: dict[str, list[object]]
) -> list[dict]:
    """The places that masking ``values_by_task`` in ``input_dir`` will replace.

    Call it BEFORE the mask. One entry per file and question: ``task_id``,
    ``file`` (relative to ``input_dir``), ``words`` and ``numbers`` (how many
    occurrences of a text answer and of a numeric one), ``program`` (is the
    file source code) and ``breaks_python`` (does a ``.py`` file that parses
    now stop parsing once ALL answers of the capsule are masked).
    """
    targets = {task: _answer_targets(values) for task, values in values_by_task.items()}
    every = _answer_targets([v for values in values_by_task.values() for v in values])
    places: list[dict] = []
    for root, dirs, files in os.walk(input_dir):
        dirs.sort()
        for name in sorted(files):
            path = Path(root) / name
            if not _is_value_scan_target(path):
                continue
            try:
                if path.stat().st_size > 5_000_000:
                    continue
                text = path.read_bytes().decode("utf-8", "surrogateescape")
            except OSError:  # pragma: no cover - read race
                continue
            here = []
            for task, (numbers, words) in targets.items():
                found = {
                    "words": len(_leak_spans(text, [], words)),
                    "numbers": len(_leak_spans(text, numbers, [])),
                }
                if any(found.values()):
                    here.append({"task_id": task, **found})
            if not here:
                continue
            breaks = (
                path.suffix.lower() == ".py"
                and _parses(text)
                and not _parses(_redact_text(text, *every)[0])
            )
            common = {
                "file": path.relative_to(input_dir).as_posix(),
                "program": _is_program(path, text),
                "breaks_python": breaks,
            }
            places.extend({**one, **common} for one in here)
    return places


def questions_to_check(places: list[dict]) -> list[str]:
    """Questions whose own answer is a word that a shipped program contained.

    A number hidden in a program is most often a result somebody noted there;
    a word is most often something the program needs or prints.
    """
    return sorted({p["task_id"] for p in places if p["program"] and p["words"]})


# EOF
