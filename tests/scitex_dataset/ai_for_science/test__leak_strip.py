#!/usr/bin/env python3
"""Masking an answer value leaves every other byte of the file alone."""

from scitex_dataset.ai_for_science._leak_strip import (
    _VALUE_REDACTION,
    _mask_value_leaks,
)


def test_masking_an_answer_keeps_the_bytes_that_are_not_utf8(tmp_path):
    # Arrange
    table = tmp_path / "table.csv"
    table.write_bytes(b"Jos\xe9,10 \xb5g,48.31\r\nM\xfcller,20 \xb5g,0.4\n")
    hidden = _VALUE_REDACTION.encode("ascii")

    # Act
    _mask_value_leaks(tmp_path, [48.31])

    # Assert
    assert table.read_bytes() == (
        b"Jos\xe9,10 \xb5g," + hidden + b"\r\nM\xfcller,20 \xb5g,0.4\n"
    )


# EOF
