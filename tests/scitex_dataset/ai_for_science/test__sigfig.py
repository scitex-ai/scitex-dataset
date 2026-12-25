#!/usr/bin/env python3
"""Tests for ai_for_science._sigfig (sig-fig-aware float comparison).

The numeric family's n==1 / degenerate-PI fallback fires on real data,
so every branch of ``sigfigs`` and ``is_close_sigfig`` is exercised with
real values (no mocks).
"""

import json

import pytest

from scitex_dataset.ai_for_science._score import score_numeric, score_submission
from scitex_dataset.ai_for_science._sigfig import is_close_sigfig, sigfigs


class TestSigfigsBranches:
    def test_empty_string_is_zero(self):
        # Arrange
        value = ""
        # Act
        n = sigfigs(value)
        # Assert
        assert n == 0

    def test_sign_is_stripped(self):
        # Arrange — leading minus must not count as a figure.
        value = "-0.59375"
        # Act
        n = sigfigs(value)
        # Assert
        assert n == 5

    def test_plus_sign_is_stripped(self):
        # Arrange
        value = "+12.5"
        # Act
        n = sigfigs(value)
        # Assert
        assert n == 3

    def test_bare_sign_only_is_zero(self):
        # Arrange — only a sign, nothing after it.
        value = "-"
        # Act
        n = sigfigs(value)
        # Assert
        assert n == 0

    def test_scientific_notation_counts_mantissa(self):
        # Arrange
        value = "1.9E-05"
        # Act
        n = sigfigs(value)
        # Assert
        assert n == 2

    def test_scientific_notation_lower_e(self):
        # Arrange
        value = "1.00e3"
        # Act
        n = sigfigs(value)
        # Assert
        assert n == 3

    def test_zero_is_one(self):
        # Arrange
        value = 0
        # Act
        n = sigfigs(value)
        # Assert
        assert n == 1

    def test_decimal_with_integer_part(self):
        # Arrange
        value = "12.34"
        # Act
        n = sigfigs(value)
        # Assert
        assert n == 4

    def test_pure_fractional_strips_leading_zeros(self):
        # Arrange
        value = "0.0059375"
        # Act
        n = sigfigs(value)
        # Assert
        assert n == 5

    def test_integer_trailing_zeros_are_ambiguous(self):
        # Arrange — "100" trailing zeros conservatively count as 1 SF.
        value = "100"
        # Act
        n = sigfigs(value)
        # Assert
        assert n == 1

    def test_plain_integer_counts_digits(self):
        # Arrange
        value = "305"
        # Act
        n = sigfigs(value)
        # Assert
        assert n == 3


class TestIsCloseSigfig:
    def test_agrees_at_published_precision(self):
        # Arrange
        reference = 0.9996
        # Act
        ok = is_close_sigfig(0.99956, reference)
        # Assert
        assert ok is True

    def test_precision_loss_is_rejected(self):
        # Arrange — 0.59 loses precision vs the 5-SF reference.
        reference = "0.59375"
        # Act
        ok = is_close_sigfig(0.59, reference)
        # Assert
        assert ok is False

    def test_zero_reference_uses_abs_tol(self):
        # Arrange — b == 0 falls back to the absolute tolerance.
        reference = 0
        # Act
        ok = is_close_sigfig(1e-12, reference)
        # Assert
        assert ok is True

    def test_zero_reference_rejects_far_value(self):
        # Arrange
        reference = 0
        # Act
        ok = is_close_sigfig(1.0, reference)
        # Assert
        assert ok is False


def test_score_uses_reference_place():
    # Arrange
    pairs = [(0.9, 0.5), (0.9, 1.7), (0.05, 0.09), (0.87, 0.83), (9.8, 9.4)]
    # Act
    scores = [score_numeric([ref], answer) for ref, answer in pairs]
    # Assert
    assert scores == [False] * len(pairs)


def test_score_submission_respects_reference_precision(tmp_path):
    # Arrange
    task_id = "corebench/capsule-1__hard__q0"
    answers = tmp_path / "answers.jsonl"
    record = {"task_id": task_id, "answer": {"value": 0.9}}
    answers.write_text(json.dumps(record) + "\n")
    submission = [{"task_id": task_id, "answer": 1.7}]
    # Act
    results = score_submission("corebench", submission, answers=answers)
    # Assert
    assert results[0]["verdict"] == "wrong"


def test_sigfig_includes_both_exact_boundaries():
    # Arrange
    reference = "9.80e-2"
    # Act
    scores = [is_close_sigfig(x, reference) for x in (0.09795, 0.09805, 0.09806)]
    # Assert
    assert scores == [True, True, False]


def test_score_keeps_text_reference_trailing_zeroes(tmp_path):
    # Arrange
    task_id = "corebench/capsule-1__hard__q0"
    answers = tmp_path / "answers.jsonl"
    record = {"task_id": task_id, "answer": {"value": "0.900"}}
    answers.write_text(json.dumps(record) + "\n")
    submission = [{"task_id": task_id, "answer": 0.91}]
    # Act
    results = score_submission("corebench", submission, answers=answers)
    # Assert
    assert results[0]["verdict"] == "wrong"


def test_identical_reruns_keep_reference_precision():
    # Arrange
    references = [0.1] * 3
    # Act
    scores = [score_numeric(references, x) for x in (0.05, 0.15, 0.16)]
    # Assert
    assert scores == [True, True, False]


if __name__ == "__main__":
    import os

    pytest.main([os.path.abspath(__file__), "-v"])

# EOF
