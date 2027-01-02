"""Check copyable examples without executing shared database operations."""

import ast
import re
import shlex
import textwrap
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
SOURCES = ROOT / "src/scitex_dataset/_sphinx_html/_sources"
GUIDES = [ROOT / "README.md", SOURCES / "index.rst.txt", SOURCES / "quickstart.rst.txt"]


def _blocks(guide, language):
    text = guide.read_text(encoding="utf-8")
    if guide.suffix == ".md":
        return re.findall(rf"^```{language}\n(.*?)^```", text, re.M | re.S)
    pattern = rf"^\.\. code-block:: {language}\n\n((?:    [^\n]*\n|\n)+)"
    return [textwrap.dedent(block) for block in re.findall(pattern, text, re.M)]


@pytest.mark.parametrize("guide", GUIDES, ids=lambda path: path.name)
def test_python_index_preview_only_describes_store(guide):
    # Arrange
    blocks = _blocks(guide, "python")
    # Act
    calls = {
        ast.unparse(node.func).split(".")[-1]
        for block in blocks
        for node in ast.walk(ast.parse(block))
        if isinstance(node, ast.Call)
    }
    # Assert
    index_api = {"store_description", "db_build", "db_search", "db_show_stats"}
    assert calls & index_api == {"store_description"}


@pytest.mark.parametrize("guide", GUIDES, ids=lambda path: path.name)
def test_cli_index_preview_only_runs_dry_run(guide):
    # Arrange
    blocks = _blocks(guide, "bash")
    # Act
    commands = [
        shlex.split(line, comments=True)
        for block in blocks
        for line in block.replace("\\\n", " ").splitlines()
        if re.match(r"\s*scitex-dataset\s+db\b", line)
    ]
    # Assert
    assert commands == [["scitex-dataset", "db", "build", "--dry-run"]]
