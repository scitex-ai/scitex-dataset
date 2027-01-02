#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# Timestamp: "2026-05-18 00:00:00 (ywatanabe)"
# File: tests/scitex_dataset/test_search.py

"""Tests for search functionality."""

import pytest

from scitex_dataset import filter_results, search_datasets, sort_datasets

SAMPLE_DATASETS = [
    {
        "id": "ds001",
        "name": "Memory Task Study",
        "modalities": ["mri", "eeg"],
        "primary_modality": "mri",
        "n_subjects": 30,
        "tasks": ["memory recall", "rest"],
        "downloads": 100,
        "readme": "A study about memory and cognition.",
    },
    {
        "id": "ds002",
        "name": "Motor Learning",
        "modalities": ["mri"],
        "primary_modality": "mri",
        "n_subjects": 15,
        "tasks": ["finger tapping"],
        "downloads": 50,
        "readme": None,
    },
    {
        "id": "ds003",
        "name": "EEG Resting State",
        "modalities": ["eeg"],
        "primary_modality": "eeg",
        "n_subjects": 50,
        "tasks": ["rest"],
        "downloads": 200,
        "readme": "Resting state EEG recordings.",
    },
]


def test_search_by_modality_eeg_returns_two_rows():
    # Arrange
    datasets = SAMPLE_DATASETS
    # Act
    results = search_datasets(datasets, modality="eeg")
    # Assert
    assert len(results) == 2


def test_search_by_modality_eeg_returns_only_eeg_datasets():
    # Arrange
    datasets = SAMPLE_DATASETS
    # Act
    results = search_datasets(datasets, modality="eeg")
    # Assert
    assert all("eeg" in d["modalities"] for d in results)


def test_search_by_min_subjects_returns_two_rows():
    # Arrange
    datasets = SAMPLE_DATASETS
    # Act
    results = search_datasets(datasets, min_subjects=20)
    # Assert
    assert len(results) == 2


def test_search_by_min_subjects_returns_only_high_count_datasets():
    # Arrange
    datasets = SAMPLE_DATASETS
    # Act
    results = search_datasets(datasets, min_subjects=20)
    # Assert
    assert all(d["n_subjects"] >= 20 for d in results)


def test_search_by_task_contains_rest_returns_two_rows():
    # Arrange
    datasets = SAMPLE_DATASETS
    # Act
    results = search_datasets(datasets, task_contains="rest")
    # Assert
    assert len(results) == 2


def test_search_text_query_memory_returns_one_row():
    # Arrange
    datasets = SAMPLE_DATASETS
    # Act
    results = search_datasets(datasets, text_query="memory")
    # Assert
    assert len(results) == 1


def test_search_text_query_memory_returns_matching_id():
    # Arrange
    datasets = SAMPLE_DATASETS
    # Act
    results = search_datasets(datasets, text_query="memory")
    # Assert
    assert results[0]["id"] == "ds001"


def test_search_has_readme_true_returns_two_rows():
    # Arrange
    datasets = SAMPLE_DATASETS
    # Act
    results = search_datasets(datasets, has_readme=True)
    # Assert
    assert len(results) == 2


def test_search_has_readme_true_returns_only_non_null_readmes():
    # Arrange
    datasets = SAMPLE_DATASETS
    # Act
    results = search_datasets(datasets, has_readme=True)
    # Assert
    assert all(d["readme"] for d in results)


def test_search_combined_modality_and_min_subjects_returns_one_row():
    # Arrange
    datasets = SAMPLE_DATASETS
    # Act
    results = search_datasets(datasets, modality="mri", min_subjects=20)
    # Assert
    assert len(results) == 1


def test_search_combined_modality_and_min_subjects_returns_matching_id():
    # Arrange
    datasets = SAMPLE_DATASETS
    # Act
    results = search_datasets(datasets, modality="mri", min_subjects=20)
    # Assert
    assert results[0]["id"] == "ds001"


@pytest.mark.parametrize(
    "descending, expected",
    [(True, [3, 1, 0, 2, 4]), (False, [1, 3, 0, 2, 4])],
)
def test_sort_dates_keeps_missing_records_last_in_input_order(descending, expected):
    # Arrange
    rows = [
        {"created": None},
        {"created": "2024-01-01"},
        {},
        {"created": "2025-01-01"},
        {"created": ""},
    ]
    # Act
    ordered = sort_datasets(rows, by="created", descending=descending)
    # Assert
    assert ordered == [rows[i] for i in expected]


def test_sort_downloads_ranks_zero_before_unknown():
    # Arrange
    rows = [{"downloads": None}, {"downloads": 0}]
    # Act
    ordered = sort_datasets(rows)
    # Assert
    assert ordered == [{"downloads": 0}, {"downloads": None}]


def test_sort_by_downloads_descending_places_top_downloads_first():
    # Arrange
    datasets = SAMPLE_DATASETS
    # Act
    results = sort_datasets(datasets, by="downloads", descending=True)
    # Assert
    assert results[0]["id"] == "ds003"


def test_sort_by_downloads_descending_places_low_downloads_last():
    # Arrange
    datasets = SAMPLE_DATASETS
    # Act
    results = sort_datasets(datasets, by="downloads", descending=True)
    # Assert
    assert results[-1]["id"] == "ds002"


def test_sort_by_n_subjects_ascending_places_lowest_first():
    # Arrange
    datasets = SAMPLE_DATASETS
    # Act
    results = sort_datasets(datasets, by="n_subjects", descending=False)
    # Assert
    assert results[0]["id"] == "ds002"


def test_sort_by_n_subjects_ascending_places_highest_last():
    # Arrange
    datasets = SAMPLE_DATASETS
    # Act
    results = sort_datasets(datasets, by="n_subjects", descending=False)
    # Assert
    assert results[-1]["id"] == "ds003"


# EOF


def test_search_datasets_refuses_words_instead_of_records():
    # Arrange
    words = "EEG epilepsy"
    # Act
    # Assert
    with pytest.raises(TypeError, match="db_search"):
        search_datasets(words)


def test_unknown_subjects_excluded_from_upper_bound():
    # Arrange
    records = [{"id": "unknown"}, {"id": "empty", "n_subjects": 0}]
    # Act
    matches = search_datasets(records, max_subjects=5)
    # Assert
    assert matches == [records[1]]


def test_unknown_subjects_excluded_from_lower_bound():
    # Arrange
    records = [{}, {"n_subjects": None}, {"n_subjects": 0}]
    # Act
    matches = search_datasets(records, min_subjects=0)
    # Assert
    assert matches == [records[2]]


def test_index_preserves_unknown_subject_count():
    # Arrange
    from scitex_dataset._index_schema import row_values

    records = [{"id": "1"}, {"id": "2", "n_subjects": 0}]
    # Act
    counts = [row_values(record, "dandi")["n_subjects"] for record in records]
    # Assert
    assert counts == [None, 0]


@pytest.mark.parametrize(
    "options, expected",
    [({}, [2, 1]), ({"limit": None}, [2, 1]), ({"limit": 0}, []), ({"limit": 1}, [2])],
)
def test_filter_results_respects_limit_after_ranking(options, expected):
    # Arrange
    records = [{"downloads": 1}, {"downloads": 2}]
    # Act
    results = filter_results(records, **options)
    # Assert
    assert [row["downloads"] for row in results] == expected
