"""Exercise the installed Hub client against a small local snapshot."""

import subprocess
import sys
from pathlib import Path

import pytest


@pytest.mark.parametrize(
    ("call", "relative"),
    [
        ("download_dataset('hf', 'demo/sample', 'cache')", "."),
        ("download_dataset('huggingface', 'demo/sample', 'cache')", "."),
        ("huggingface_download_file('demo/sample', 'data.csv', 'cache')", "data.csv"),
    ],
)
def test_download_returns_cached_hub_path(tmp_path, call, relative):
    # Arrange
    revision = "a" * 40
    repo = tmp_path / "cache/datasets--demo--sample"
    snapshot = repo / "snapshots" / revision
    snapshot.mkdir(parents=True)
    (snapshot / "data.csv").write_text("value\n42\n")
    (repo / "refs").mkdir()
    (repo / "refs/main").write_text(revision)
    # The Hub reads its offline flag at import time.
    env = {
        "HF_HUB_OFFLINE": "1",
        "HOME": str(tmp_path),
        "PYTHONPATH": str(Path(__file__).resolve().parents[2] / "src"),
        "PYTHONDONTWRITEBYTECODE": "1",
    }
    # Act
    result = subprocess.run(
        [sys.executable, "-c", f"import scitex_dataset as sd; print(sd.{call})"],
        env=env,
        cwd=tmp_path,
        check=True,
        capture_output=True,
        text=True,
    )
    # Assert
    assert Path(result.stdout.strip()) == snapshot / relative
