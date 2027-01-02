"""The ``fetch`` command, against a real HTTP server on 127.0.0.1."""

import json

import pytest
from click.testing import CliRunner

from scitex_dataset._cli import main
from scitex_dataset.general import figshare
from tests._scripted_http import scripted_server


@pytest.fixture
def fetch_figshare():
    """Run ``general figshare fetch`` against scripted replies."""
    original = figshare.FIGSHARE_API

    def _fetch(replies, *options):
        with scripted_server(replies) as server:
            figshare.FIGSHARE_API = server["url"]
            return CliRunner().invoke(
                main, ["general", "figshare", "fetch", "-n", "2", *options]
            )

    yield _fetch
    figshare.FIGSHARE_API = original


def test_refused_fetch_prints_the_reason_without_a_traceback(fetch_figshare):
    # Arrange
    replies = [(403, {}, {})]
    # Act
    result = fetch_figshare(replies)
    # Assert
    assert result.output.splitlines()[-1].startswith(
        "Error: figshare: the server refused"
    )


def test_empty_fetch_identifies_source_and_preserves_output(fetch_figshare, tmp_path):
    # Arrange
    output = tmp_path / "records.json"
    output.write_bytes(b'[{"id": 7}]')
    # Act
    result = fetch_figshare([(200, {}, [])], "-o", str(output))
    # Assert
    assert (result.exit_code, result.output.strip(), output.read_bytes()) == (
        1,
        "No catalog records returned by figshare. No output file was written.",
        b'[{"id": 7}]',
    )


def test_fetch_without_output_file_says_that_nothing_was_saved(fetch_figshare):
    # Arrange
    articles = [{"id": 1, "title": "a"}, {"id": 2, "title": "b"}]
    replies = [(200, {}, articles), (200, {}, articles[0]), (200, {}, articles[1])]
    # Act
    result = fetch_figshare(replies)
    # Assert
    assert "Nothing was saved; -o FILE saves the records." in result.output


def test_fetch_with_output_file_does_not_mention_it(fetch_figshare, tmp_path):
    # Arrange
    articles = [{"id": 1, "title": "a"}, {"id": 2, "title": "b"}]
    replies = [(200, {}, articles), (200, {}, articles[0]), (200, {}, articles[1])]
    # Act
    result = fetch_figshare(replies, "-o", str(tmp_path / "records.json"))
    # Assert
    assert "Nothing was saved" not in result.output


@pytest.mark.parametrize("count, noun", [(1, "record"), (2, "records")])
def test_offline_fetch_counts_catalog_records(count, noun):
    # Arrange
    args = ["pharmacology", "moleculenet", "fetch", "-n", str(count)]
    # Act
    result = CliRunner().invoke(main, args)
    # Assert
    assert f"Fetched {count} catalog {noun}" in result.output.splitlines()


def test_saved_count_matches_catalog_file(tmp_path):
    # Arrange
    output = tmp_path / "catalog.json"
    args = ["pharmacology", "moleculenet", "fetch", "-n", "1", "-o", str(output)]
    # Act
    result = CliRunner().invoke(main, args)
    # Assert
    size = len(json.loads(output.read_text()))
    assert f"Saved {size} catalog record to {output}" in result.output.splitlines()
